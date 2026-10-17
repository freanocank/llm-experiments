#!/usr/bin/env python3
"""Evaluate the 20-pair selection-only SFT against its matched v2 control."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil

import numpy as np

from analyze_sft_ablation import paired_metrics, verify_run
from grpo_client import RewardClient
from sft_support import read_jsonl, sha, write_json


ROOT = Path(__file__).resolve().parents[1]
CONTROL_ARM = 'expanded_depth32_lore_ui'
CANDIDATE_ARM = 'luna_selection_only'
CONTROL_REPORT = ROOT / 'reports/sft-expanded-expanded_depth32_lore_ui-20260923'
CONTROL_RUN = ROOT / 'runs/2026-09-23_sft_expanded_depth32_lore_ui_01'
CANDIDATE_RUN = ROOT / 'runs/2026-09-23_sft_luna_selection_only_01'
PROTOCOL = ROOT / 'configs/sft_luna_selection_20260923.json'
ORIGINAL = ROOT / 'reports/validation-2026-09-22-v2/comparison.local.json'
CANONICAL = ROOT / 'data/prepared/ek2-real-v0.1/canonical/valid.jsonl'


def read_json(path):
    return json.loads(path.read_text())


def verify_sealed_report(folder):
    manifest = read_json(folder / 'analysis-manifest.json')
    seen = set()
    for item in manifest['files']:
        path = (folder / item['path']).resolve()
        if item['path'] in seen or not path.is_relative_to(folder.resolve()) or sha(path) != item['sha256']:
            raise ValueError('Control report file changed or duplicated: ' + str(path))
        seen.add(item['path'])
    required = {'summary.json', 'comparison.local.json', CONTROL_ARM + '_scores.local.json'}
    if not required.issubset(seen):
        raise ValueError('Control report omits required files')


def inputs():
    verify_sealed_report(CONTROL_REPORT)
    old = read_json(ORIGINAL)
    canonical = read_jsonl(CANONICAL)
    control = read_json(CONTROL_REPORT / 'comparison.local.json')
    scores = read_json(CONTROL_REPORT / (CONTROL_ARM + '_scores.local.json'))
    summary = read_json(CONTROL_REPORT / 'summary.json')
    _, control_result = verify_run(ROOT, CONTROL_RUN)
    protocol = read_json(PROTOCOL)
    if protocol['status'] != 'FROZEN_BEFORE_TRAINING' or sha(PROTOCOL) != sha(CANDIDATE_RUN / 'inputs/frozen_protocol.json'):
        raise ValueError('Candidate protocol differs from frozen source')
    if protocol['control_run'] != str(CONTROL_RUN.relative_to(ROOT)) or protocol['candidate_run'] != str(CANDIDATE_RUN.relative_to(ROOT)):
        raise ValueError('Run paths differ from frozen protocol')
    if sha(ROOT / protocol['dataset'] / 'manifest.json') != protocol['dataset_manifest_sha256']:
        raise ValueError('Candidate dataset changed')
    if summary['sources'][CONTROL_ARM] != {'run': str(CONTROL_RUN.relative_to(ROOT)),
                                          'manifest_sha256': sha(CONTROL_RUN / 'run-manifest.json')}:
        raise ValueError('Control report points to a different run')
    if summary['results'][CONTROL_ARM] != control_result:
        raise ValueError('Control report run metadata differs')
    if not (len(old) == len(canonical) == len(control) == len(scores) == 200):
        raise ValueError('Expected exactly 200 complete paired records')
    for i, (o, c, r, s) in enumerate(zip(old, canonical, control, scores), 1):
        identity = (c['segment_id'], c['leakage_group_id'], c['source'], c['target'])
        for item in (o, r):
            if tuple(item[k] for k in ('segment_id', 'group_id', 'source', 'reference')) != identity:
                raise ValueError(f'Control/validation identity mismatch at {i}')
        if (s['segment_id'], s['group_id']) != identity[:2] or s['raw_text'].strip() != r[CONTROL_ARM] or s['COMET'] != r[CONTROL_ARM + '_COMET']:
            raise ValueError(f'Control scored output mismatch at {i}')
        for arm in ('base', 'sft', 'deepseek'):
            if o[arm] != r[arm] or o[arm + '_COMET'] != r[arm + '_COMET']:
                raise ValueError(f'Historical output mismatch at {i}: {arm}')
    if (control_result['steps'], control_result['rank'], control_result['learning_rate'], control_result['initialization']) != (6928, 8, 5e-6, 'fresh_base'):
        raise ValueError('Matched SFT control is incompatible')
    return old, control, summary, control_result, protocol


def candidate_inputs(control_result, protocol, old):
    _, result = verify_run(ROOT, CANDIDATE_RUN)
    if (result['status'], result['arm'], result['steps'], result['rank'], result['learning_rate'], result['initialization']) != ('PASS', CANDIDATE_ARM, 6928, 8, 5e-6, 'fresh_base'):
        raise ValueError('Candidate training is incomplete or incompatible')
    checkpoints = result['checkpoints']
    selected = min(checkpoints, key=lambda c: (c['loss'], c['step']))
    if [c['step'] for c in checkpoints] != protocol['validation_steps'] or (selected['step'], selected['path'], selected['loss']) != (result['selected_step'], result['selected_adapter'], result['selected_valid_loss']):
        raise ValueError('Candidate checkpoint schedule or selection differs')
    if sha(ROOT / selected['path'] / 'adapters.safetensors') != selected['sha256']:
        raise ValueError('Selected adapter hash changed')
    if not result['reload_greedy_equal'] or abs(result['reload_loss_difference']) > 1e-5 or not result['base_weight_unchanged']:
        raise ValueError('Candidate reload/base integrity failed')
    if result['supervised_tokens_seen'] != protocol['supervised_tokens']:
        raise ValueError('Candidate supervised-token count changed')
    if result['baseline_valid_loss'] != control_result['baseline_valid_loss']:
        raise ValueError('Candidate baseline validation differs from control')
    control_steps = read_jsonl(CONTROL_RUN / 'logs/train_steps.jsonl')
    steps = read_jsonl(CANDIDATE_RUN / 'logs/train_steps.jsonl')
    if not (len(steps) == len(control_steps) == 6928) or sum(x['supervised_tokens'] for x in steps) != result['supervised_tokens_seen']:
        raise ValueError('Candidate training accounting differs')
    if [x['segment_id'] for x in steps] != read_json(CANDIDATE_RUN / 'inputs/training_order.json')['ids']:
        raise ValueError('Candidate logged order differs from frozen order')
    changed_positions = [i + 1 for i, (a, b) in enumerate(zip(steps, control_steps)) if a['segment_id'] != b['segment_id']]
    if len(changed_positions) != 20:
        raise ValueError('Expected exactly 20 changed training positions')
    raw = read_jsonl(CANDIDATE_RUN / 'outputs/translations.local.jsonl')
    if len(raw) != 200 or result['translations'] != 200:
        raise ValueError('Missing validation translations')
    for i, (o, r) in enumerate(zip(old, raw), 1):
        if (o['segment_id'], o['group_id']) != (r['segment_id'], r['group_id']):
            raise ValueError(f'Candidate validation identity mismatch at {i}')
    return result, raw, steps, changed_positions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'reports/sft-luna-selection-20260923')
    parser.add_argument('--preflight', action='store_true', help='Verify frozen inputs and completed control only')
    args = parser.parse_args()
    old, control, prior, control_result, protocol = inputs()
    if args.preflight:
        print(json.dumps({'status': 'CONTROL_PREFLIGHT_PASSED', 'records': len(old),
                          'control_metrics': {k: prior['aggregate_metrics'][k][CONTROL_ARM] for k in ('COMET', 'BLEU', 'chrF')},
                          'candidate_training': 'NOT_CHECKED'}, ensure_ascii=False))
        return
    result, raw, steps, changed = candidate_inputs(control_result, protocol, old)
    output = args.output.resolve()
    if output.exists():
        raise ValueError('Use a new analysis directory; never overwrite evidence')
    output.mkdir(parents=True)
    write_json(output / 'analysis-started.json', {'utc': datetime.now(timezone.utc).isoformat(),
               'candidate_run_manifest_sha256': sha(CANDIDATE_RUN / 'run-manifest.json'),
               'control_report_manifest_sha256': sha(CONTROL_REPORT / 'analysis-manifest.json'),
               'frozen_protocol_sha256': sha(PROTOCOL)})
    client = RewardClient(ROOT, output / 'comet_worker.log', 'mps')
    try:
        response = client.request(op='score', lexical_metrics=True, samples=[
            {'src': o['source'], 'ref': o['reference'], 'mt': r['raw_text'].strip()}
            for o, r in zip(old, raw)])
        if len(response['scores']) != 200 or not np.isfinite(response['scores']).all():
            raise ValueError('Incomplete or nonfinite COMET scores')
        worker_ready = client.ready
    finally:
        client.close()
    for row, score in zip(raw, response['scores']):
        row['COMET'] = float(score)
    write_json(output / (CANDIDATE_ARM + '_scores.local.json'), raw)
    texts = {a: [r[a] for r in control] for a in ('base', 'sft', 'deepseek', CONTROL_ARM)}
    comet = {a: np.array([r[a + '_COMET'] for r in control]) for a in texts}
    texts[CANDIDATE_ARM] = [r['raw_text'].strip() for r in raw]
    comet[CANDIDATE_ARM] = np.array(response['scores'])
    aggregate, bootstrap, signatures, groups, _ = paired_metrics(texts, comet, old)
    if groups != 21:
        raise ValueError('Expected 21 frozen leakage groups')
    for metric in ('COMET', 'BLEU', 'chrF'):
        if abs(aggregate[metric][CANDIDATE_ARM] - (float(np.mean(response['scores'])) if metric == 'COMET' else response[metric])) > 1e-8:
            raise ValueError('Scorer and independent aggregate differ: ' + metric)
        for a in ('base', 'sft', 'deepseek', CONTROL_ARM):
            if abs(aggregate[metric][a] - prior['aggregate_metrics'][metric][a]) > 1e-8:
                raise ValueError('Cached comparison metric not reproduced: ' + metric + '/' + a)
    contrasts, bootstrap_deltas = {}, {}
    for comparator in (CONTROL_ARM, 'deepseek', 'sft'):
        label = CANDIDATE_ARM + '_minus_' + comparator
        contrasts[label], bootstrap_deltas[label] = {}, {}
        for metric in aggregate:
            delta = bootstrap[metric][CANDIDATE_ARM] - bootstrap[metric][comparator]
            contrasts[label][metric] = {'delta': aggregate[metric][CANDIDATE_ARM] - aggregate[metric][comparator],
                'paired_group_bootstrap_95_percent': [float(v) for v in np.quantile(delta, [.025, .975])]}
            bootstrap_deltas[label][metric] = delta.tolist()
    comparison = []
    for old_row, control_row, candidate_row in zip(old, control, raw):
        row = dict(old_row)
        row[CONTROL_ARM] = control_row[CONTROL_ARM]
        row[CONTROL_ARM + '_COMET'] = control_row[CONTROL_ARM + '_COMET']
        row[CANDIDATE_ARM] = candidate_row['raw_text'].strip()
        row[CANDIDATE_ARM + '_COMET'] = candidate_row['COMET']
        row[CANDIDATE_ARM + '_COMET_delta_vs_control'] = candidate_row['COMET'] - control_row[CONTROL_ARM + '_COMET']
        row[CANDIDATE_ARM + '_format_risk_flags'] = candidate_row['format_risk_flags']
        row[CANDIDATE_ARM + '_stop_reason'] = candidate_row['stop_reason']
        comparison.append(row)
    summary = {'status': 'COMPLETE', 'scope': 'EXPLORATORY_200_DEVELOPMENT_ROWS_NOT_FINAL_TEST',
        'records': 200, 'groups': groups, 'single_changed_training_variable': protocol['single_changed_training_variable'],
        'changed_training_positions': changed, 'changed_training_position_count': len(changed),
        'control_result': control_result, 'candidate_result': result, 'aggregate_metrics': aggregate,
        'contrasts': contrasts, 'signatures': signatures, 'comet_worker': worker_ready,
        'bootstrap': {'unit': 'leakage_group', 'resamples': 2000, 'seed': 42,
                      'same_draws_all_systems': True, 'multiplicity_adjustment': False},
        'sources': {'candidate_run': str(CANDIDATE_RUN.relative_to(ROOT)),
                    'candidate_manifest_sha256': sha(CANDIDATE_RUN / 'run-manifest.json'),
                    'control_report': str(CONTROL_REPORT.relative_to(ROOT)),
                    'control_report_manifest_sha256': sha(CONTROL_REPORT / 'analysis-manifest.json'),
                    'frozen_protocol_sha256': sha(PROTOCOL), 'canonical_valid_sha256': sha(CANONICAL)},
        'limitations': ['20 model-selected replacements are project originals, not human-certified corrections',
                        'Training steps match but supervised tokens differ by 22',
                        'One training seed and repeatedly inspected development records',
                        'Bootstrap intervals are descriptive without multiple-comparison correction',
                        'COMET and BLEU do not certify localization style or contextual correctness',
                        'Final test and challenge sets remain unused']}
    write_json(output / 'summary.json', summary)
    write_json(output / 'comparison.local.json', comparison)
    write_json(output / 'bootstrap_deltas.json', bootstrap_deltas)
    write_json(output / 'training_steps.json', steps)
    for name in ('analyze_luna_selection_sft.py', 'analyze_sft_ablation.py', 'grpo_client.py',
                 'grpo_reward_worker.py', 'grpo_rewards.py', 'sft_support.py'):
        shutil.copyfile(ROOT / 'scripts' / name, output / name)
    write_json(output / 'analysis-manifest.json', {'completed_utc': datetime.now(timezone.utc).isoformat(),
        'files': [{'path': p.name, 'bytes': p.stat().st_size, 'sha256': sha(p)}
                  for p in sorted(output.iterdir()) if p.is_file() and p.name != 'analysis-manifest.json']})
    print(json.dumps({'metrics': aggregate, 'contrasts': contrasts,
                      'selected_step': result['selected_step'], 'caps': result['caps'], 'empty': result['empty']},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
