#!/usr/bin/env python3
"""Score fixed low-LR endpoints and compare matched high-LR cached outputs."""
import argparse
import json
from pathlib import Path
import shutil

import numpy as np

from analyze_sft_ablation import paired_metrics, verify_run
from compare_expanded_candidate import load_report
from grpo_client import RewardClient
from sft_support import read_jsonl, sha, utc, write_json

ROOT = Path(__file__).resolve().parents[1]


def audit_run(run):
    manifest, result = verify_run(ROOT, run)
    config = json.loads((run / 'inputs/config.json').read_text())
    parent = ROOT / config['parent_run']
    parent_manifest, parent_result = verify_run(ROOT, parent)
    if sha(parent / 'run-manifest.json') != config['parent_manifest_sha256']:
        raise ValueError('Parent changed')
    steps = read_jsonl(run / 'logs/train_steps.jsonl')
    order = json.loads((run / 'inputs/training_orders.json').read_text())
    if [s['step'] for s in steps] != list(range(6929, 10393)) or len(steps) != result['new_steps']:
        raise ValueError('New steps incomplete')
    if [s['segment_id'] for s in steps] != order['new_ids'] or len(set(order['new_ids'])) != 3464:
        raise ValueError('Continuation sample order differs')
    if sum(s['supervised_tokens'] for s in steps) != result['new_supervised_tokens'] or result['new_supervised_tokens'] != config['new_supervised_tokens']:
        raise ValueError('Supervised token accounting differs')
    if result['total_supervised_tokens'] != 193092 + result['new_supervised_tokens'] or result['total_steps'] != 10392:
        raise ValueError('Cumulative accounting differs')
    if order['inherited_epoch1_ids'] != json.loads((parent / 'inputs/training_order.json').read_text())['ids']:
        raise ValueError('Parent epoch order changed')
    if set(order['epoch2_full_ids']) != set(order['inherited_epoch1_ids']) or len(order['epoch2_full_ids']) != 6928:
        raise ValueError('Epoch2 is not a permutation of the same corpus')
    if json.loads((run / 'outputs/resume_check.json').read_text())['status'] != 'PASS' or json.loads((run / 'outputs/first_update_replay_check.json').read_text())['status'] != 'PASS':
        raise ValueError('Restore or first update audit failed')
    if [c['step'] for c in result['checkpoints']] != [6928, 8660, 10392]:
        raise ValueError('Preregistered endpoints differ')
    for checkpoint in result['checkpoints']:
        for name, key in [('adapters.safetensors', 'sha256'), ('optimizer.safetensors', 'optimizer_sha256')]:
            if sha(ROOT / checkpoint['path'] / name) != checkpoint[key]:
                raise ValueError('Checkpoint changed')
        v = json.loads((run / f"outputs/valid_step_{checkpoint['step']}.json").read_text())
        recomputed = sum(r['loss'] * r['target_tokens'] for r in v['rows']) / sum(r['target_tokens'] for r in v['rows'])
        if len(v['rows']) != 200 or abs(recomputed - checkpoint['loss']) > 1e-12:
            raise ValueError('Checkpoint loss inconsistent')
    selected = min(result['checkpoints'], key=lambda c: (c['loss'], c['step']))
    if selected['step'] != result['selected_step'] or selected['path'] != result['selected_adapter']:
        raise ValueError('Validation-loss selection mismatch')
    lrcheck = json.loads((run / 'outputs/learning_rate_restore_check.json').read_text())
    if lrcheck['status'] != 'PASS' or not lrcheck['moments_and_counter_exact'] or lrcheck['optimizer_reset']:
        raise ValueError('Low-LR Adam restore check failed')
    if abs(lrcheck['effective_learning_rate'] - config['learning_rate']) > 1e-11 or any(abs(s['learning_rate'] - config['learning_rate']) > 1e-11 for s in steps):
        raise ValueError('Effective learning rate differs from protocol')
    control_config = json.loads((ROOT / config['matched_control_protocol']).read_text())
    fields = ['model','base_sha256','dataset','dataset_manifest_sha256','seed','rank','last_blocks','lora_direct_scale','dropout','batch_size','lr_schedule','gradient_clip_norm','max_sequence_tokens','truncation','parent_run','parent_manifest_sha256','initial_adapter','initial_step','train_count','first_epoch_supervised_tokens','additional_steps','validation_steps','comparison_steps','checkpoint_selection','sample_order','order_file','runtime_helpers','technical_probe','recovery_every_new_steps','reference_report','new_supervised_tokens','test_challenge','no_new_api_calls']
    if any(config[k] != control_config[k] for k in fields) or config['learning_rate'] != 1e-6 or control_config['learning_rate'] != 5e-6:
        raise ValueError('Matched learning-rate ablation differs in other settings')
    high_run = ROOT / config['matched_control_run']
    verify_run(ROOT, high_run)
    high_steps = read_jsonl(high_run / 'logs/train_steps.jsonl')
    if [(r['step'], r['segment_id'], r['supervised_tokens']) for r in steps] != [(r['step'], r['segment_id'], r['supervised_tokens']) for r in high_steps]:
        raise ValueError('Matched control order or budget differs')
    return manifest, result, config, steps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    run, output = args.run.resolve(), args.output.resolve()
    if output.exists():
        raise ValueError('Use a new analysis attempt')
    manifest, result, config, steps = audit_run(run)
    control_arm, controls, control_run, control_result, control_summary = load_report(ROOT / config['reference_report'])
    if control_run != ROOT / config['parent_run'] or control_result['selected_step'] != 6928:
        raise ValueError('Unexpected one-epoch comparator')
    canonical = read_jsonl(ROOT / config['dataset'] / 'canonical/valid.jsonl')
    if len(controls) != 200 or len(canonical) != 200:
        raise ValueError('Incomplete validation')
    for old, row in zip(controls, canonical):
        if (old['segment_id'], old['group_id'], old['source'], old['reference']) != (row['segment_id'], row['leakage_group_id'], row['source'], row['target']):
            raise ValueError('Validation identity or full text differs')
    high_report = ROOT / config['matched_control_report']
    high_manifest = json.loads((high_report / 'analysis-manifest.json').read_text())
    for item in high_manifest['files']:
        if sha(high_report / item['path']) != item['sha256']:
            raise ValueError('Matched high-LR scoring cache changed')
    high_rows = json.loads((high_report / 'comparison.local.json').read_text())
    high_summary = json.loads((high_report / 'summary.json').read_text())
    if len(high_rows) != 200 or high_summary['sources']['run'] != config['matched_control_run']:
        raise ValueError('Matched high-LR comparator incomplete or wrong run')
    for old, high in zip(controls, high_rows):
        if any(old[k] != high[k] for k in ('segment_id','group_id','source','reference')):
            raise ValueError('Matched high-LR identity or full text differs')
    raw = {}
    for step, arm in [(8660, 'low_lr_1p25'), (10392, 'low_lr_1p5')]:
        rows = read_jsonl(run / f'outputs/step_{step}_translations.local.jsonl')
        if [(r['segment_id'], r['group_id']) for r in rows] != [(r['segment_id'], r['group_id']) for r in controls]:
            raise ValueError('Translation identity/order incomplete')
        if any(not r['raw_text'].strip() or r['stop_reason'] == 'max_tokens' for r in rows):
            raise ValueError('Empty/capped output retained; resolve without dropping rows or scoring a prefix')
        if result['generation'][str(step)]['translations'] != 200 or result['generation'][str(step)]['caps'] or result['generation'][str(step)]['empty']:
            raise ValueError('Generation accounting failed')
        raw[arm] = rows
    output.mkdir(parents=True)
    sources = {'run': str(run.relative_to(ROOT)), 'run_manifest_sha256': sha(run / 'run-manifest.json'),
               'control_report': config['reference_report'],
               'control_report_manifest_sha256': sha(ROOT / config['reference_report'] / 'analysis-manifest.json'),
               'matched_high_lr_report': config['matched_control_report'],
               'matched_high_lr_report_manifest_sha256': sha(high_report / 'analysis-manifest.json')}
    write_json(output / 'analysis-started.json', {'utc': utc(), 'sources': sources})
    # Preserve the exact full requests before the scorer checks capacity.
    requests = {arm: [{'src': r['source'], 'ref': r['reference'], 'mt': o['raw_text'].strip()} for r, o in zip(controls, rows)] for arm, rows in raw.items()}
    write_json(output / 'full-score-inputs.local.json', requests)
    client = RewardClient(ROOT, output / 'comet_worker.log', 'mps')
    worker_metrics = {}
    try:
        for arm, rows in raw.items():
            response = client.request(op='score', lexical_metrics=True, samples=requests[arm])
            values = np.array(response['scores'])
            if len(values) != 200 or not np.isfinite(values).all():
                raise ValueError('Incomplete COMET; no partial mean')
            for row, value in zip(rows, values):
                row['COMET'] = float(value)
            write_json(output / f'{arm}_scores.local.json', rows)
            worker_metrics[arm] = {'COMET': float(values.mean()), 'BLEU': response['BLEU'], 'chrF': response['chrF']}
            print(json.dumps({'arm': arm, **worker_metrics[arm]}), flush=True)
    finally:
        client.close()
    texts = {'epoch_1p0': [r[control_arm] for r in controls], 'deepseek_original': [r['deepseek'] for r in controls]}
    comet = {'epoch_1p0': np.array([r[control_arm + '_COMET'] for r in controls]), 'deepseek_original': np.array([r['deepseek_COMET'] for r in controls])}
    for arm, rows in raw.items():
        texts[arm] = [r['raw_text'].strip() for r in rows]
        comet[arm] = np.array([r['COMET'] for r in rows])
    for source_arm, arm in [('epoch_1p25', 'high_lr_1p25'), ('epoch_1p5', 'high_lr_1p5')]:
        texts[arm] = [r[source_arm] for r in high_rows]
        comet[arm] = np.array([r[source_arm + '_COMET'] for r in high_rows])
    aggregate, boot, signatures, groups, _ = paired_metrics(texts, comet, controls)
    for metric in aggregate:
        if abs(aggregate[metric]['epoch_1p0'] - control_summary['aggregate_metrics'][metric][control_arm]) > 1e-8:
            raise ValueError('One-epoch score differs from frozen cache')
        for arm in raw:
            if abs(aggregate[metric][arm] - worker_metrics[arm][metric]) > 1e-8:
                raise ValueError('Worker and aggregate metric disagree')
    for source_arm, arm in [('epoch_1p25', 'high_lr_1p25'), ('epoch_1p5', 'high_lr_1p5')]:
        for metric in aggregate:
            if abs(aggregate[metric][arm] - high_summary['aggregate_metrics'][metric][source_arm]) > 1e-8:
                raise ValueError('Cached high-LR metrics do not reproduce')
    contrasts, deltas = {}, {}
    for candidate, reference in [('low_lr_1p25', 'high_lr_1p25'), ('low_lr_1p5', 'high_lr_1p5'), ('low_lr_1p25', 'epoch_1p0'), ('low_lr_1p5', 'epoch_1p0'), ('low_lr_1p5', 'low_lr_1p25'), ('low_lr_1p25', 'deepseek_original'), ('low_lr_1p5', 'deepseek_original')]:
        key = candidate + '_minus_' + reference
        deltas[key] = {m: (boot[m][candidate] - boot[m][reference]).tolist() for m in aggregate}
        contrasts[key] = {m: {'delta': aggregate[m][candidate] - aggregate[m][reference],
                             'paired_group_bootstrap_95_percent': np.quantile(deltas[key][m], [.025, .975]).tolist()} for m in aggregate}
    comparison = []
    for i, old in enumerate(controls):
        row = {k: old[k] for k in ['segment_id', 'group_id', 'source', 'reference']}
        for arm in texts:
            row[arm] = texts[arm][i]
            row[arm + '_COMET'] = float(comet[arm][i])
        row.update(human_preference='', human_evaluation='')
        comparison.append(row)
    summary = {'utc': utc(), 'scope': 'EXPLORATORY_SAME_200_DEVELOPMENT_NOT_FINAL_TEST', 'records': 200, 'groups': groups,
               'sources': sources, 'result': result, 'aggregate_metrics': aggregate, 'contrasts': contrasts,
               'selected_step_by_predeclared_validation_loss': result['selected_step'], 'signatures': signatures,
               'bootstrap': {'resamples': 2000, 'seed': 42, 'unit': 'leakage_group', 'multiplicity_adjustment': False},
               'changes_vs_epoch1': {arm: {'higher_COMET': int((comet[arm] > comet['epoch_1p0'] + 1e-8).sum()),
                   'lower_COMET': int((comet[arm] < comet['epoch_1p0'] - 1e-8).sum()),
                   'identical_translations': sum(x == y for x, y in zip(texts[arm], texts['epoch_1p0']))} for arm in raw},
               'both_development_means_above_original_deepseek': {arm: all(aggregate[m][arm] > aggregate[m]['deepseek_original'] for m in ['COMET', 'BLEU']) for arm in raw},
               'limitations': ['Same repeatedly inspected development set; no final test or challenge',
                              'One training seed; intervals unadjusted for repeated exploration',
                              'Versus high-LR at the same endpoint only continuation LR changes; versus epoch1 LR and exposure both change',
                              'Original DeepSeek single cache kept distinct from ten repeats and shared-assets batch',
                              'Metric directions are not human judgments']}
    write_json(output / 'summary.json', summary)
    write_json(output / 'comparison.local.json', comparison)
    write_json(output / 'bootstrap_deltas.json', deltas)
    write_json(output / 'training_steps.json', steps)
    for name in [Path(__file__).name, 'analyze_sft_ablation.py', 'compare_expanded_candidate.py', 'grpo_client.py', 'grpo_reward_worker.py', 'grpo_rewards.py', 'sft_support.py']:
        shutil.copyfile(ROOT / 'scripts' / name, output / name)
    lines = ['# v2 rank16低学习率续训：1e-6 对照 5e-6', '', '同一200条开发验证，21组；最终test/challenge未使用。全部端点均报告，选点仍按预先规定的验证loss。', '', '| 系统 | COMET | BLEU | chrF |', '|---|---:|---:|---:|']
    for arm in ['epoch_1p0', 'low_lr_1p25', 'high_lr_1p25', 'low_lr_1p5', 'high_lr_1p5', 'deepseek_original']:
        lines.append(f"| {arm} | {aggregate['COMET'][arm]:.6f} | {aggregate['BLEU'][arm]:.3f} | {aggregate['chrF'][arm]:.3f} |")
    lines += ['', f"最低验证loss选中累计第{result['selected_step']}步。差异区间、全部全文译文和未填写的人工评价字段保留在本目录。", '', '分数属于开发探索；均值超过对照也不等于最终测试获胜。']
    (output / 'README_ZH.md').write_text('\n'.join(lines) + '\n')
    write_json(output / 'analysis-manifest.json', {'utc': utc(), 'files': [{'path': p.name, 'sha256': sha(p)} for p in sorted(output.iterdir()) if p.is_file()]})
    print(json.dumps({'status': 'COMPLETE', 'metrics': aggregate, 'selected_step': result['selected_step']}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
