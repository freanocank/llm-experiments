#!/usr/bin/env python3
"""Read back the isolated GRPO LR trial without repeating neural scoring."""
import argparse
import ast
import json
import math
from pathlib import Path

import numpy as np

from analyze_sft_ablation import paired_metrics, verify_run
from sft_support import read_jsonl, sha, utc, write_json
from verify_sft_v2_low_lr_20260924 import check_manifest, final_audit, upstream_audit

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / 'reports/grpo-low-lr-queue-20260924-v2'
PROTOCOL = ROOT / 'configs/grpo_strong_v2_rank16_low_lr_20260924.json'
OLD = ROOT / 'runs/2026-09-24_metricx_strong_sft_grpo_g_01'
SMOKE = ROOT / 'runs/2026-09-24_metricx_strong_sft_low_lr_smoke_02'
RUN = ROOT / 'runs/2026-09-24_metricx_strong_sft_low_lr_01'
REPORT = ROOT / 'reports/strong-sft-grpo-low-lr-20260924'


def preflight():
    for planned in (SMOKE, RUN):
        meta = json.loads((planned / 'run-manifest.json').read_text())
        assert meta['status'] == 'planned' and meta['run_id'] == planned.name
        assert all((planned / part).is_dir() for part in ('inputs','outputs','logs'))
        assert not (planned / 'logs/events.jsonl').exists()
    config = json.loads(PROTOCOL.read_text())
    old_config = json.loads((ROOT / 'configs/grpo_strong_v2_rank16_20260924.json').read_text())
    restored = json.loads(PROTOCOL.read_text())
    for key in ('version', 'hypothesis', 'primary_contrast', 'adaptations'):
        restored[key] = old_config[key]
    for key in ('experiment_label', 'matched_control'):
        restored.pop(key)
    assert restored['optimizer']['learning_rate'] == 2.5e-6
    restored['optimizer']['learning_rate'] = 5e-6
    assert restored == old_config, 'Undeclared training configuration changed'
    old_name = 'run_metricx_grpo_v2_rank16_20260924.py'
    new_name = 'run_metricx_grpo_v2_rank16_low_lr_20260924.py'
    old = (ROOT / 'scripts' / old_name).read_text()
    new = (ROOT / 'scripts' / new_name).read_text()
    assert old.count('5e-6') == 3
    expected = old.replace(old_name, new_name).replace('5e-6', "config['optimizer']['learning_rate']")
    expected = expected.replace("'configs/grpo_20260922_v5_metricx.json'",
                                "'configs/grpo_strong_v2_rank16_low_lr_20260924.json'")
    assert new == expected, 'Runner changed beyond three LR uses and its file identities'
    ast.parse(new)
    assert config['reward'] == old_config['reward']
    assert config['validation'] == old_config['validation']
    g = upstream_audit()
    low = final_audit(ROOT / 'runs/2026-09-24_sft_v2_rank16_low_lr_01',
                      ROOT / 'reports/sft-v2-low-lr-20260924')
    assert low['selected_step'] == 6928
    return {'status': 'PASS', 'scope': 'CPU_FROZEN_INPUT_CODE_DIFF_AND_TRIGGER_AUDIT',
            'only_training_change': 'GRPO initial LR 5e-6 to 2.5e-6',
            'old_G_audit': g, 'low_lr_SFT_audit': low,
            'new_runner_sha256': sha(ROOT / 'scripts' / new_name),
            'GPU_smoke': 'NOT_RUN', 'test_challenge': 'NOT_USED'}


def audit_training(run, expected_groups, mode):
    _, result = verify_run(ROOT, run)
    assert result['status'] == 'PASS' and result['mode'] == mode
    assert result['groups'] == expected_groups and result['rollouts'] == expected_groups * 4
    assert sha(run / 'inputs/frozen_protocol.json') == sha(PROTOCOL)
    config = json.loads(PROTOCOL.read_text())
    steps = read_jsonl(run / 'logs/train_steps.jsonl')
    raw = read_jsonl(run / 'outputs/unscored_rollouts.local.jsonl')
    scored = read_jsonl(run / 'outputs/rollouts.local.jsonl')
    order = json.loads((run / 'inputs/training_order.json').read_text())['ids']
    for records in (steps, raw, scored):
        assert [r['step'] for r in records] == list(range(1, expected_groups + 1))
        assert [r['segment_id'] for r in records] == order
    for log, before, after in zip(steps, raw, scored):
        assert math.isclose(log['learning_rate'], 2.5e-6 * (1-(log['step']-1)/1003),
                            abs_tol=1e-15, rel_tol=0)
        assert math.isfinite(log['loss']) and math.isfinite(log['gradient_norm_before_clip'])
        assert log['max_logp_difference'] <= .05
        assert log['max_candidate_mean_logp_difference'] <= .005
        assert all(before[k] == after[k] for k in ('step','segment_id','source','reference','prompt_tokens'))
        assert len(before['candidates']) == len(after['candidates']) == 4
        for a, b in zip(before['candidates'], after['candidates']):
            assert all(a[k] == b[k] for k in a), 'Candidate changed or truncated during scoring'
            assert b['metricx_formatted_tokens'] <= config['reward']['input_limit_including_eos']
            assert all(math.isfinite(b[k]) for k in ('metricx_raw','reward','advantage'))
    assert steps[-1]['optimizer_updates'] + steps[-1]['zero_variance_groups'] == expected_groups
    assert result['reload_greedy_tokens_equal'] and abs(result['reload_loss_difference']) <= 1e-5
    assert result['native_precision_round_trip_exact'] and result['base_hash_unchanged']
    original_run = ROOT / 'runs/2026-09-24_metricx_strong_sft_smoke_g_02' if mode == 'smoke' else OLD
    old_first = read_jsonl(original_run / 'outputs/rollouts.local.jsonl')[0]
    current_first = scored[0]
    assert current_first['segment_id'] == old_first['segment_id']
    for a, b in zip(old_first['candidates'], current_first['candidates']):
        for field in ('raw_text','completion_ids','old_logp','metricx_raw','reward','advantage'):
            assert a[field] == b[field], 'Initial forward/reward differs before applying the changed LR'
    old_step = read_jsonl(original_run / 'logs/train_steps.jsonl')[0]
    assert steps[0]['loss'] == old_step['loss']
    assert steps[0]['gradient_norm_before_clip'] == old_step['gradient_norm_before_clip']
    if mode == 'smoke':
        assert result['smoke_max_logp_difference'] <= .05
        assert result['smoke_max_mean_logp_difference'] <= .005
    else:
        old_order = json.loads((OLD / 'inputs/training_order.json').read_text())['ids']
        assert order == old_order
    return result, {'status': 'PASS', 'groups': expected_groups,
                    'candidates_completely_scored': expected_groups * 4,
                    'actual_LR_schedule_verified': True,
                    'first_forward_reward_gradient_equal_to_original_G': True,
                    'native_reload_verified': True, 'run_manifest_sha256': sha(run / 'run-manifest.json')}


def final():
    result, training = audit_training(RUN, 1003, 'train')
    check_manifest(REPORT)
    original_report = ROOT / 'reports/strong-sft-grpo-g-20260924'
    check_manifest(original_report)
    new = json.loads((REPORT / 'comparison.local.json').read_text())
    old = json.loads((original_report / 'comparison.local.json').read_text())
    summary = json.loads((REPORT / 'summary.json').read_text())
    assert len(new) == len(old) == 200
    identity = ('segment_id','group_id','source','reference','S','S_COMET','deepseek','deepseek_COMET')
    assert [[r[k] for k in identity] for r in new] == [[r[k] for k in identity] for r in old]
    checkpoints = result['checkpoints']
    chosen = min(checkpoints, key=lambda x: (x['valid_MetricX'], x['step']))
    assert chosen['step'] == result['selected_step']
    assert [p['step'] for p in checkpoints] == [250,500,750,1003]
    for cp in checkpoints:
        assert sha(ROOT / cp['path'] / 'adapters.safetensors') == cp['sha256']
        rows = json.loads((RUN / f"outputs/valid_step_{cp['step']:04d}.local.json").read_text())['rows']
        assert len(rows) == 200
        assert [(r['segment_id'],r['group_id']) for r in rows] == [(r['segment_id'],r['group_id']) for r in new]
        assert abs(sum(r['MetricX'] for r in rows)/200-cp['valid_MetricX']) < 1e-10
        if cp['step'] == chosen['step']:
            assert [r['raw_text'].strip() for r in rows] == [r['G'] for r in new]
            assert all(r['stop_reason'] != 'max_tokens' and r['raw_text'].strip() for r in rows)
    texts = {'G_low_lr':[r['G'] for r in new], 'G_original':[r['G'] for r in old],
             'S':[r['S'] for r in old], 'DeepSeek_original':[r['deepseek'] for r in old]}
    scores = {'G_low_lr':np.array([r['G_COMET'] for r in new]),
              'G_original':np.array([r['G_COMET'] for r in old]),
              'S':np.array([r['S_COMET'] for r in old]),
              'DeepSeek_original':np.array([r['deepseek_COMET'] for r in old])}
    aggregate, bootstrap, signatures, groups, _ = paired_metrics(texts, scores, old)
    for metric, values in aggregate.items():
        assert abs(values['G_low_lr']-summary['aggregate_metrics'][metric]['G']) < 1e-8
    contrasts = {}
    for arm in ('G_original','S','DeepSeek_original'):
        contrasts['G_low_lr_minus_'+arm] = {metric:{
            'delta':aggregate[metric]['G_low_lr']-aggregate[metric][arm],
            'paired_group_bootstrap_95_percent':np.quantile(
                bootstrap[metric]['G_low_lr']-bootstrap[metric][arm],[.025,.975]).tolist()
            } for metric in aggregate}
    paired = {'utc':utc(),'records':200,'groups':groups,'aggregate_metrics':aggregate,
              'contrasts':contrasts,'signatures':signatures,
              'scope':'SINGLE_SEED_REPEATED_DEVELOPMENT_NOT_FINAL_TEST',
              'source_manifests':{str(p.relative_to(ROOT)):sha(p/'analysis-manifest.json')
                                  for p in (original_report, REPORT)},
              'selection':'Each GRPO run independently follows its preregistered minimum MetricX rule',
              'bootstrap':{'resamples':2000,'seed':42,'unit':'leakage_group','multiplicity_adjustment':False}}
    paired_path = QUEUE / 'paired-results.json'
    assert not paired_path.exists()
    write_json(paired_path, paired)
    return {**training,'records':200,'selected_step':chosen['step'],
            'paired_results_sha256':sha(paired_path),'report_manifest_sha256':sha(REPORT/'analysis-manifest.json'),
            'metrics':aggregate,'test_challenge':'NOT_USED','archive':'PENDING'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['preflight','smoke','final'], required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists(), 'Use a new evidence path'
    if args.mode == 'preflight':
        result = preflight()
    elif args.mode == 'smoke':
        _, result = audit_training(SMOKE,50,'smoke')
    else:
        result = final()
    write_json(args.output, {'utc':utc(),'protocol_sha256':sha(PROTOCOL),**result})
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
