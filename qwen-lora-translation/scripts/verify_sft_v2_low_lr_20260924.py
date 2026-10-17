#!/usr/bin/env python3
"""CPU preflight and independent read-back for the fixed low-LR experiment."""
import argparse
import json
import math
from pathlib import Path

from sft_support import read_jsonl, sha, utc, write_json

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / 'configs/sft_v2_low_lr_20260924.json'
MATCHED_FIELDS = ['model', 'base_sha256', 'dataset', 'dataset_manifest_sha256',
    'seed', 'rank', 'last_blocks', 'lora_direct_scale', 'dropout', 'batch_size',
    'lr_schedule', 'gradient_clip_norm', 'max_sequence_tokens', 'truncation',
    'parent_run', 'parent_manifest_sha256', 'initial_adapter', 'initial_step',
    'train_count', 'first_epoch_supervised_tokens', 'additional_steps',
    'validation_steps', 'comparison_steps', 'checkpoint_selection', 'sample_order',
    'order_file', 'runtime_helpers', 'technical_probe', 'recovery_every_new_steps',
    'reference_report', 'new_supervised_tokens', 'test_challenge', 'no_new_api_calls']


def check_manifest(folder, name='analysis-manifest.json', base=None):
    manifest = json.loads((folder / name).read_text())
    entries = manifest.get('files', manifest.get('inputs', []) + manifest.get('outputs', []))
    for item in entries:
        if sha((base or folder) / item['path']) != item['sha256']:
            raise ValueError('Source changed: ' + item['path'])
    return len(entries)


def preflight():
    import mlx.core as mx
    mx.set_default_device(mx.cpu)
    import mlx.optimizers as optim
    from mlx.utils import tree_flatten
    from run_sft_v2_low_lr_20260924 import restore_adam

    config = json.loads(PROTOCOL.read_text())
    high = json.loads((ROOT / config['matched_control_protocol']).read_text())
    differences = [key for key in MATCHED_FIELDS if config[key] != high[key]]
    if differences or config['learning_rate'] != 1e-6 or high['learning_rate'] != 5e-6:
        raise ValueError('Matched settings differ: ' + repr(differences))
    count = 0
    for item in config['frozen_sources']:
        if sha(ROOT / item['path']) != item['sha256']:
            raise ValueError('Frozen source changed: ' + item['path'])
        count += 1
    for key in ('parent_run', 'matched_control_run'):
        folder = ROOT / config[key]
        if json.loads((folder / 'run-manifest.json').read_text())['status'] != 'complete':
            raise ValueError('Incomplete control')
        count += check_manifest(folder, 'run-manifest.json', ROOT.parent)
    for key in ('reference_report', 'matched_control_report'):
        count += check_manifest(ROOT / config[key])
    package = ROOT / config['dataset']
    if sha(package / 'manifest.json') != config['dataset_manifest_sha256']:
        raise ValueError('Dataset changed')
    count += check_manifest(package, 'manifest.json')
    rows = read_jsonl(package / 'canonical/train_sft.jsonl')
    valid = read_jsonl(package / 'canonical/valid.jsonl')
    if len(rows) != 6928 or len(valid) != 200:
        raise ValueError('Population changed')
    if {r['segment_id'] for r in rows} & {r['segment_id'] for r in valid} or {r['leakage_group_id'] for r in rows} & {r['leakage_group_id'] for r in valid}:
        raise ValueError('Train/valid overlap')
    order = json.loads((ROOT / config['order_file']).read_text())
    by_id = {r['segment_id']: r for r in rows}
    if len(by_id) != 6928 or len(order['new_ids']) != 3464 or len(set(order['new_ids'])) != 3464:
        raise ValueError('Sample identity/count changed')
    tokens = sum(by_id[i]['tokens']['supervised'] for i in order['new_ids'])
    if tokens != 96841 or tokens != config['new_supervised_tokens']:
        raise ValueError('Token budget changed')
    steps = read_jsonl(ROOT / config['matched_control_run'] / 'logs/train_steps.jsonl')
    if [r['segment_id'] for r in steps] != order['new_ids']:
        raise ValueError('Matched sample order changed')
    adapter = ROOT / config['initial_adapter']
    optimizer = optim.Adam(learning_rate=config['learning_rate'], betas=[.9, .999], eps=1e-8, bias_correction=True)
    restored = restore_adam(optimizer, adapter, config, config['initial_step'])
    # Deliberately wrong parent metadata must fail, rather than silently reset Adam.
    rejected = False
    try:
        restore_adam(optim.Adam(1e-6), adapter, {**config, 'parent_learning_rate': 2e-6}, config['initial_step'])
    except ValueError:
        rejected = True
    if not rejected:
        raise ValueError('Incorrect parent learning rate was accepted')
    # All real saved moments/counter remain byte-identical after the LR override.
    saved = dict(mx.load(str(adapter / 'optimizer.safetensors')))
    actual = dict(tree_flatten(optimizer.state))
    changed = [k for k in saved if not bool(mx.array_equal(saved[k], actual[k]).item())]
    if changed != ['learning_rate']:
        raise ValueError('Unexpected optimizer state changes: ' + repr(changed))
    return {'status': 'PASS', 'scope': 'CPU_STATIC_AND_REAL_ADAM_RESTORE_NOT_GPU_TRAINING',
        'verified_source_files': count, 'matched_fields': MATCHED_FIELDS,
        'only_effective_training_setting_changed': {'learning_rate': [5e-6, 1e-6]},
        'train_records': 6928, 'valid_records': 200, 'new_steps': 3464,
        'new_supervised_tokens': tokens, 'restored_real_adam': restored,
        'state_tensor_names_changed': changed, 'wrong_parent_learning_rate_rejected': rejected,
        'GPU_restore_loss_and_first_update': 'NOT_RUN_UNTIL_UPSTREAM_G_EXITS',
        'final_test_challenge': 'NOT_OPENED_NOT_USED'}


def final_audit(run, report):
    import numpy as np
    from sacrebleu.metrics import BLEU, CHRF
    from analyze_sft_v2_low_lr_20260924 import audit_run
    manifest, result, config, steps = audit_run(run)
    checked = check_manifest(report)
    summary = json.loads((report / 'summary.json').read_text())
    rows = json.loads((report / 'comparison.local.json').read_text())
    canonical = read_jsonl(ROOT / config['dataset'] / 'canonical/valid.jsonl')
    if len(rows) != 200 or summary['records'] != 200:
        raise ValueError('Full 200 scores are required')
    expected = [(r['segment_id'], r['leakage_group_id'], r['source'], r['target']) for r in canonical]
    if [(r['segment_id'], r['group_id'], r['source'], r['reference']) for r in rows] != expected:
        raise ValueError('Scored full texts or identities differ')
    references = [r['reference'] for r in rows]
    metrics = {}
    for arm in summary['aggregate_metrics']['COMET']:
        scores = [r[arm + '_COMET'] for r in rows]
        texts = [r[arm] for r in rows]
        if any(not math.isfinite(s) for s in scores):
            raise ValueError('Nonfinite COMET')
        metrics[arm] = {'COMET': sum(scores) / len(scores),
            'BLEU': BLEU(tokenize='zh').corpus_score(texts, [references]).score,
            'chrF': CHRF().corpus_score(texts, [references]).score}
        for metric, value in metrics[arm].items():
            if abs(value - summary['aggregate_metrics'][metric][arm]) > 1e-8:
                raise ValueError('Independent metric read-back differs: ' + arm + metric)
    for step, arm in [(8660, 'low_lr_1p25'), (10392, 'low_lr_1p5')]:
        raw = read_jsonl(run / f'outputs/step_{step}_translations.local.jsonl')
        if [r['raw_text'].strip() for r in raw] != [r[arm] for r in rows]:
            raise ValueError('Scored text differs from raw generation')
    draws = json.loads((report / 'bootstrap_deltas.json').read_text())
    for comparison, values in summary['contrasts'].items():
        candidate, baseline = comparison.split('_minus_')
        for metric, value in values.items():
            if abs(value['delta'] - (metrics[candidate][metric] - metrics[baseline][metric])) > 1e-10:
                raise ValueError('Paired delta mismatch')
            expected_ci = np.quantile(draws[comparison][metric], [.025, .975])
            if not np.allclose(expected_ci, value['paired_group_bootstrap_95_percent'], rtol=0, atol=1e-10):
                raise ValueError('Bootstrap interval mismatch')
    return {'status': 'PASS', 'scope': 'FULL_200_READBACK_AND_FIXED_PROTOCOL_AUDIT',
        'run_manifest_sha256': sha(run / 'run-manifest.json'),
        'report_manifest_sha256': sha(report / 'analysis-manifest.json'),
        'checked_report_files': checked, 'records': 200, 'metrics': metrics,
        'new_steps': len(steps), 'new_supervised_tokens': result['new_supervised_tokens'],
        'selected_step': result['selected_step'], 'test_challenge': 'NOT_USED',
        'charts_and_excel': 'PENDING_VERIFIED_ARCHIVE'}


def upstream_audit():
    from sacrebleu.metrics import BLEU, CHRF
    from analyze_sft_ablation import verify_run
    run = ROOT / 'runs/2026-09-24_metricx_strong_sft_grpo_g_01'
    report = ROOT / 'reports/strong-sft-grpo-g-20260924'
    manifest, result = verify_run(ROOT, run)
    check_manifest(report)
    summary = json.loads((report / 'summary.json').read_text())
    rows = json.loads((report / 'comparison.local.json').read_text())
    canonical = read_jsonl(ROOT / 'data/prepared/ek2-expanded-sft-v2-lore-ui/canonical/valid.jsonl')
    if len(rows) != 200 or summary['records'] != 200 or result['status'] != 'PASS' or result['groups'] != 1003:
        raise ValueError('Upstream G has not completed all training and scoring')
    if [(r['segment_id'], r['group_id'], r['source'], r['reference']) for r in rows] != [(r['segment_id'], r['leakage_group_id'], r['source'], r['target']) for r in canonical]:
        raise ValueError('G scoring population/text mismatch')
    log = read_jsonl(run / 'logs/train_steps.jsonl')
    raw = read_jsonl(run / 'outputs/unscored_rollouts.local.jsonl')
    scored = read_jsonl(run / 'outputs/rollouts.local.jsonl')
    if any([r['step'] for r in values] != list(range(1, 1004)) for values in (log, raw, scored)):
        raise ValueError('Missing G training groups')
    for before, after in zip(raw, scored):
        if any(before[k] != after[k] for k in ['step', 'segment_id', 'source', 'reference', 'prompt_tokens']):
            raise ValueError('G source group changed during scoring')
        if len(before['candidates']) != 4 or len(after['candidates']) != 4:
            raise ValueError('G candidate omitted')
        for a, b in zip(before['candidates'], after['candidates']):
            if any(a[k] != b[k] for k in a):
                raise ValueError('G candidate changed during scoring')
            if b['metricx_formatted_tokens'] > 1536 or any(not math.isfinite(b[k]) for k in ['metricx_raw', 'reward', 'advantage']):
                raise ValueError('G capacity or scoring failure')
    chosen = min(result['checkpoints'], key=lambda c: (c['valid_MetricX'], c['step']))
    if chosen['step'] != result['selected_step']:
        raise ValueError('G checkpoint selection changed')
    selected = json.loads((run / f"outputs/valid_step_{chosen['step']:04d}.local.json").read_text())['rows']
    if [r['raw_text'].strip() for r in selected] != [r['G'] for r in rows]:
        raise ValueError('G raw/scored translations differ')
    metrics = {}
    for arm, key in [('A', 'base'), ('B', 'sft'), ('E', 'deepseek'), ('S', 'S'), ('G', 'G')]:
        texts = [r[key] for r in rows]
        scores = [r[key + '_COMET'] for r in rows]
        if any(not math.isfinite(v) for v in scores):
            raise ValueError('G report has nonfinite score')
        references = [[r['reference'] for r in rows]]
        metrics[arm] = {'COMET': sum(scores) / 200,
            'BLEU': BLEU(tokenize='zh').corpus_score(texts, references).score,
            'chrF': CHRF().corpus_score(texts, references).score}
        for metric, value in metrics[arm].items():
            if abs(value - summary['aggregate_metrics'][metric][arm]) > 1e-8:
                raise ValueError('G aggregate read-back mismatch')
    return {'status': 'PASS', 'scope': 'COMPLETED_G_READBACK_NO_NEURAL_RESCORING',
        'run_manifest_sha256': sha(run / 'run-manifest.json'),
        'analysis_manifest_sha256': sha(report / 'analysis-manifest.json'),
        'groups': 1003, 'full_candidates_scored': 4012, 'records': 200,
        'selected_step': chosen['step'], 'metrics': metrics,
        'charts_and_excel': 'PENDING_SEPARATE_G_ARCHIVE', 'test_challenge': 'NOT_USED'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['preflight', 'upstream', 'final'], required=True)
    parser.add_argument('--run', type=Path)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError('Preserve prior audit; choose a new output')
    if args.mode == 'preflight':
        result = preflight()
    elif args.mode == 'upstream':
        result = upstream_audit()
    else:
        result = final_audit(args.run.resolve(), args.report.resolve())
    write_json(args.output, {'utc': utc(), 'protocol_sha256': sha(PROTOCOL), **result})
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
