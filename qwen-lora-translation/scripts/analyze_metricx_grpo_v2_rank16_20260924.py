#!/usr/bin/env python3
"""Score selected MetricX-GRPO validation checkpoints with independent COMET."""
import argparse
from datetime import datetime, timezone
from importlib import metadata
import json
from pathlib import Path
import shutil

import numpy as np

from analyze_sft_ablation import paired_metrics, verify_run
from compare_expanded_candidate import load_report
from corpus_rules import syntax_flags
from grpo_client import RewardClient
from sft_support import read_jsonl, sha, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', nargs='+', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    if output.exists():
        raise ValueError('Use a new report directory; completed analyses are immutable')
    original_path = root/'reports/validation-2026-09-22-v2/comparison.local.json'
    original = json.loads(original_path.read_text())
    canonical = read_jsonl(root/'data/prepared/ek2-real-v0.1/canonical/valid.jsonl')
    identities = [(r['segment_id'], r['group_id']) for r in original]
    if len(original) != 200 or [(r['segment_id'], r['leakage_group_id']) for r in canonical] != identities:
        raise ValueError('Validation identities or groups differ')
    if [(r['source'], r['reference']) for r in original] != [(r['source'], r['target']) for r in canonical]:
        raise ValueError('Validation references differ')
    init_report = root/'reports/sft-v2-rank16-resumed-20260924'
    init_arm, init_rows, init_run, init_result, init_summary = load_report(init_report)
    if init_result['selected_step'] != 6928:
        raise ValueError('Unexpected stronger SFT initializer')
    for old, init in zip(original,init_rows):
        if any(old[k] != init[k] for k in ('segment_id','group_id','source','reference','deepseek','deepseek_COMET')):
            raise ValueError('Stronger SFT comparison population differs')
    results, sources, logs, checkpoints, selected = {}, {}, {}, {}, {}
    protocols, orders = [], []
    for path in args.runs:
        path = path.resolve()
        manifest, result = verify_run(root, path)
        arm = result['arm']
        if arm not in ('G',) or arm in results or result['mode'] != 'train' or result['status'] != 'PASS':
            raise ValueError('Unexpected, duplicate or incomplete GRPO arm')
        if result['groups'] != 1003 or result['rollouts'] != 4012 or not result['base_hash_unchanged']:
            raise ValueError('Training budget or base weight integrity differs')
        if not result['reload_greedy_tokens_equal'] or abs(result['reload_loss_difference']) > 1e-5:
            raise ValueError('Fresh native-precision reload did not pass')
        protocol = json.loads((path/'inputs/frozen_protocol.json').read_text())
        if protocol['sft_adapter'] != init_result['selected_adapter']:
            raise ValueError('G initialized from a different SFT checkpoint')
        protocols.append(sha(path/'inputs/frozen_protocol.json'))
        order = json.loads((path/'inputs/training_order.json').read_text())['ids']
        orders.append(order)
        log = read_jsonl(path/'logs/train_steps.jsonl')
        if len(log) != 1003 or [r['step'] for r in log] != list(range(1, 1004)) or [r['segment_id'] for r in log] != order:
            raise ValueError('Incomplete or reordered step logs')
        if log[-1]['optimizer_updates'] + log[-1]['zero_variance_groups'] != 1003:
            raise ValueError('Update accounting differs from fixed group budget')
        if any(r['max_logp_difference'] > .05 or r['max_candidate_mean_logp_difference'] > .005 for r in log):
            raise ValueError('A probability gate was exceeded')
        points = []
        for checkpoint in result['checkpoints']:
            if sha(root/checkpoint['path']/'adapters.safetensors') != checkpoint['sha256']:
                raise ValueError('Saved adapter hash changed')
            step = checkpoint['step']
            validation = json.loads((path/f'outputs/valid_step_{step:04d}.local.json').read_text())
            rows = validation['rows']
            if len(rows) != 200 or [(r['segment_id'], r['group_id']) for r in rows] != identities:
                raise ValueError('Missing or misaligned checkpoint outputs')
            if abs(float(np.mean([r['MetricX'] for r in rows]))-checkpoint['valid_MetricX']) > 1e-10:
                raise ValueError('Checkpoint mean does not match recorded scores')
            points.append({k: checkpoint[k] for k in ('step', 'valid_MetricX', 'valid_BLEU', 'valid_chrF', 'path', 'sha256')})
            if step == result['selected_step']:
                selected[arm] = rows
        if [p['step'] for p in points] != protocol['validation']['steps']:
            raise ValueError('Validation schedule differs')
        chosen = min(points, key=lambda p: (p['valid_MetricX'], p['step']))
        if (chosen['step'], chosen['valid_MetricX']) != (result['selected_step'], result['selected_valid_MetricX']):
            raise ValueError('Selection does not follow the frozen rule')
        results[arm], logs[arm], checkpoints[arm] = result, log, points
        sources[arm] = {'run': str(path.relative_to(root)), 'manifest_sha256': sha(path/'run-manifest.json')}
    if len(set(protocols)) != 1 or not all(order == orders[0] for order in orders):
        raise ValueError('Branches used different protocols or source orders')
    if any(o['stop_reason']=='max_tokens' or not o['raw_text'].strip() for rows in selected.values() for o in rows):
        raise ValueError('Preserve and resolve incomplete selected translation; no partial scoring')
    output.mkdir(parents=True)
    write_json(output/'analysis-started.json', {'utc':datetime.now(timezone.utc).isoformat(), 'sources':sources})
    client = RewardClient(root,output/'comet_worker.log','mps')
    try:
        for arm, rows in selected.items():
            response = client.request(op='score',lexical_metrics=True,samples=[
                {'src':old['source'],'ref':old['reference'],'mt':row['raw_text'].strip()}
                for old,row in zip(original,rows)])
            if len(response['scores']) != 200:
                raise ValueError('Missing COMET scores; no partial means permitted')
            for row,score in zip(rows,response['scores']):
                row['COMET'] = score
            write_json(output/f'{arm}_selected_scores.local.json',rows)
            print(json.dumps({'arm':arm,'COMET':float(np.mean(response['scores'])), 'BLEU':response['BLEU'],'chrF':response['chrF']}),flush=True)
    finally:
        client.close()
    texts = {a: [r[key] for r in original] for a, key in [('A', 'base'), ('B', 'sft'), ('E', 'deepseek')]}
    comet = {a: np.array([r[key+'_COMET'] for r in original]) for a, key in [('A', 'base'), ('B', 'sft'), ('E', 'deepseek')]}
    for arm, rows in selected.items():
        texts[arm] = [r['raw_text'].strip() for r in rows]
        comet[arm] = np.array([r['COMET'] for r in rows])
    texts['S'] = [r[init_arm] for r in init_rows]
    comet['S'] = np.array([r[init_arm+'_COMET'] for r in init_rows])
    sources['S'] = {'report':str(init_report.relative_to(root)), 'manifest_sha256':sha(init_report/'analysis-manifest.json')}
    aggregate, bootstrap, signatures, groups, lexical = paired_metrics(texts, comet, original)
    for metric in aggregate:
        if abs(aggregate[metric]['S']-init_summary['aggregate_metrics'][metric][init_arm])>1e-8:
            raise ValueError('Frozen stronger SFT metrics changed')
    historical = json.loads((root/'reports/validation-2026-09-22-v2/summary.json').read_text())
    for metric in aggregate:
        for arm, key in [('A', 'base'), ('B', 'sft'), ('E', 'deepseek')]:
            if abs(aggregate[metric][arm]-historical['metrics'][metric][key]) > 1e-8:
                raise ValueError('Historical automatic metric changed')
    contrasts, deltas = {}, {}
    for left, right in [('A', 'B'), ('S', 'G'), ('E', 'G')]:
        if left not in texts or right not in texts:
            continue
        key = right+'_minus_'+left
        contrasts[key], deltas[key] = {}, {}
        for metric in aggregate:
            diff = bootstrap[metric][right]-bootstrap[metric][left]
            contrasts[key][metric] = {'delta': aggregate[metric][right]-aggregate[metric][left],
                'paired_group_bootstrap_95_percent': np.quantile(diff, [.025, .975]).tolist()}
            deltas[key][metric] = diff.tolist()
    comparison, changes, diagnostics = [], {}, {}
    for i, old in enumerate(original):
        row = dict(old)
        row.update(S=texts['S'][i], S_COMET=float(comet['S'][i]), human_preference='', human_evaluation='')
        for arm in selected:
            row[arm] = texts[arm][i]
            row[arm+'_COMET'] = float(comet[arm][i])
            row[arm+'_chrF'] = lexical['chrF'].sentence_score(texts[arm][i], [old['reference']]).score
            row[arm+'_format_risk_flags'] = syntax_flags(old['source'], texts[arm][i])
        comparison.append(row)
    for arm in selected:
        baseline = 'S'
        delta = comet[arm]-comet[baseline]
        changes[arm] = {'baseline': baseline, 'higher': int((delta > 1e-8).sum()),
            'lower': int((delta < -1e-8).sum()), 'equal_within_1e_8': int((abs(delta) <= 1e-8).sum()),
            'identical_texts': sum(a == b for a, b in zip(texts[arm], texts[baseline]))}
        diagnostics[arm] = {'validation_caps': sum(r['stop_reason'] == 'max_tokens' for r in selected[arm]),
            'validation_empty': sum(not t for t in texts[arm]),
            'format_risk_records': sum(bool(r[arm+'_format_risk_flags']) for r in comparison),
            'training_caps': sum(r['caps'] for r in logs[arm]), 'training_empty': sum(r['empty'] for r in logs[arm]),
            'max_metricx_formatted_tokens': max(r['max_metricx_formatted_tokens'] for r in logs[arm]),
            'training_update_seconds': sum(r['seconds'] for r in logs[arm]),
            'max_probability_difference': max(r['max_logp_difference'] for r in logs[arm])}
    summary = {'scope': 'SINGLE_SEED_VALIDATION_DEVELOPMENT_ONLY', 'records': 200, 'groups': groups,
        'reward_protocol':'Separate G: v2 rank16 SFT then MetricX GRPO; quality=1-raw/25, coefficients .4/.3/.2/.1; original C/D/F unchanged',
        'results': results, 'aggregate_metrics': aggregate, 'contrasts': contrasts, 'change_counts': changes,
        'diagnostics': diagnostics, 'checkpoints': checkpoints, 'sources': sources, 'signatures': signatures,
        'reference_comparison_sha256': sha(original_path), 'protocol_sha256': protocols[0],
        'bootstrap': {'unit': 'leakage_group', 'resamples': 2000, 'seed': 42, 'same_draws_all_systems': True, 'multiplicity_adjustment': False},
        'checks': {'completed_run_hashes_verified': True, 'same_training_order': True, 'all_validation_pairs_reconciled': True,
                   'frozen_selection_reproduced': True, 'historical_metrics_reproduced': True, 'native_evaluation_precision': True},
        'packages': {p: metadata.version(p) for p in ('numpy', 'sacrebleu')},
        'limitations': ['Validation selected checkpoints; no independent final-test claim',
            'MetricX and BLEU were optimized; COMET supplies another automatic metric, not human certification',
            'Single seed and unadjusted descriptive intervals', 'Format flags are review candidates, not certified errors',
            'Known reference risks retained', 'Training reward and near-zero policy objective are not held-out quality measures',
            'Concurrent timings are not isolated speed or energy benchmarks']}
    for name in ('analyze_metricx_grpo_v2_rank16_20260924.py', 'analyze_sft_ablation.py', 'corpus_rules.py', 'sft_support.py','grpo_client.py','grpo_reward_worker.py','grpo_rewards.py','compare_expanded_candidate.py'):
        shutil.copyfile(root/'scripts'/name, output/name)
    for name, value in [('summary.json', summary), ('comparison.local.json', comparison),
                        ('training_steps.json', logs), ('bootstrap_deltas.json', deltas)]:
        write_json(output/name, value)
    write_json(output/'analysis-manifest.json', {'completed_utc': datetime.now(timezone.utc).isoformat(),
        'files': [{'path': p.name, 'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(output.iterdir()) if p.is_file()]})
    print(json.dumps({'metrics': aggregate, 'diagnostics': diagnostics}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
