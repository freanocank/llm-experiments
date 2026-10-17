#!/usr/bin/env python3
"""Independent CPU checks for conditional GRPO seed replications; no GPU scoring."""
import argparse
import ast
import copy
import json
import math
from pathlib import Path

import numpy as np
from sacrebleu.metrics import BLEU, CHRF
from analyze_sft_ablation import verify_run
from sft_support import read_jsonl, sha, utc, write_json
from verify_sft_v2_low_lr_20260924 import check_manifest

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / 'reports/grpo-half-lr-replication-queue-20260927'
BASE_CONFIG = ROOT / 'configs/grpo_strong_v2_rank16_low_lr_20260924.json'
SEED42_REPORT = ROOT / 'reports/strong-sft-grpo-low-lr-20260924'


def protocol(seed):
    return ROOT / f'configs/grpo_half_lr_seed{seed}_20260927.json'


def preflight():
    old_name = 'run_metricx_grpo_v2_rank16_low_lr_20260924.py'
    new_name = 'run_metricx_grpo_seeded_20260927.py'
    text = (ROOT / 'scripts' / old_name).read_text()
    expected = text.replace(old_name, new_name)
    for before, after in [('seed=42,', "seed=config['seed'],"),
                          ('mx.random.seed(42)', "mx.random.seed(config['seed'])"),
                          ('np.random.default_rng(42)', "np.random.default_rng(config['seed'])"),
                          ('4,.6,512,42+step', "4,.6,512,config['seed']+step")]:
        assert expected.count(before) == 1
        expected = expected.replace(before, after)
    actual = (ROOT / 'scripts' / new_name).read_text()
    assert actual == expected, 'Changes beyond four seed uses and file identity'
    ast.parse(actual)
    baseline = json.loads(BASE_CONFIG.read_text())
    metadata = ('version', 'order', 'rollout_seed', 'hypothesis', 'primary_contrast',
                'experiment_label', 'adaptations', 'matched_control')
    train = read_jsonl(ROOT / 'data/prepared/ek2-real-v0.1/canonical/train_grpo.jsonl')
    assert len(train) == 1003
    orders = {s: np.random.default_rng(s).permutation(1003).tolist() for s in (42,43,44)}
    assert len({tuple(v) for v in orders.values()}) == 3
    for seed in (43,44):
        c = json.loads(protocol(seed).read_text())
        assert c['seed'] == seed and c['optimizer']['learning_rate'] == 2.5e-6
        normalized = copy.deepcopy(c)
        normalized['seed'] = baseline['seed']
        for key in metadata:
            normalized[key] = baseline[key]
        assert normalized == baseline, 'Non-seed training setting changed'
        for source in c['initialization_sources']:
            assert sha(ROOT / source['path']) == source['sha256']
        for mode in ('smoke','train'):
            run = ROOT / f'runs/2026-09-27_metricx_half_lr_seed{seed}_{mode}_01'
            m = json.loads((run/'run-manifest.json').read_text())
            assert m['status'] == 'planned' and m['generation']['seed'] == seed
            assert all((run/x).is_dir() for x in ('inputs','outputs','logs'))
            assert not (run/'logs/events.jsonl').exists()
    check_manifest(SEED42_REPORT)
    # A seed=42 substitution preserves the original four RNG arguments and
    # hence the old CPU permutation; GPU probability/reload gates run in smoke.
    return {'status':'PASS','seeds':[42,43,44], 'only_stochastic_change':'training seed',
            'four_seed_uses_verified':True,'all_other_config_values_equal':True,
            'distinct_training_orders':True,'GPU_smokes':'NOT_RUN','test_challenge':'NOT_USED'}


def training_audit(run, seed, mode):
    manifest, result = verify_run(ROOT, run)
    config = json.loads(protocol(seed).read_text())
    count = 50 if mode == 'smoke' else 1003
    assert result['status']=='PASS' and result['mode']==mode and result['arm']=='G'
    assert result['groups']==count and result['rollouts']==count*4
    assert sha(run/'inputs/frozen_protocol.json') == sha(protocol(seed))
    assert manifest['generation']['seed']==seed
    assert sha(run/'inputs/run_metricx_grpo_seeded_20260927.py') == sha(ROOT/'scripts/run_metricx_grpo_seeded_20260927.py')
    canonical=read_jsonl(ROOT/'data/prepared/ek2-real-v0.1/canonical/train_grpo.jsonl')
    idx=np.random.default_rng(seed).permutation(len(canonical)).tolist()
    if mode=='smoke':
        longest=max(range(len(canonical)),key=lambda i:canonical[i]['tokens']['prefix'])
        regression=[i for i,r in enumerate(canonical) if r['segment_id'] in config['technical_smoke']['regression_source_ids']]
        prefix=list(dict.fromkeys([longest]+regression))
        idx=prefix+[i for i in idx if i not in prefix][:count-len(prefix)]
    expected_order=[canonical[i]['segment_id'] for i in idx]
    order=json.loads((run/'inputs/training_order.json').read_text())['ids']
    assert order==expected_order
    logs=read_jsonl(run/'logs/train_steps.jsonl')
    raw=read_jsonl(run/'outputs/unscored_rollouts.local.jsonl')
    scored=read_jsonl(run/'outputs/rollouts.local.jsonl')
    for records in (logs,raw,scored):
        assert [r['step'] for r in records]==list(range(1,count+1))
        assert [r['segment_id'] for r in records]==expected_order
    for log,before,after in zip(logs,raw,scored):
        assert math.isclose(log['learning_rate'],2.5e-6*(1-(log['step']-1)/1003),abs_tol=1e-15,rel_tol=0)
        assert all(math.isfinite(log[x]) for x in ('loss','gradient_norm_before_clip','mean_reward'))
        assert log['max_logp_difference']<=.05 and log['max_candidate_mean_logp_difference']<=.005
        assert all(before[k]==after[k] for k in ('step','segment_id','source','reference','prompt_tokens'))
        assert len(before['candidates'])==len(after['candidates'])==4
        for a,b in zip(before['candidates'],after['candidates']):
            assert all(a[k]==b[k] for k in a), 'Scoring changed original full candidate'
            assert b['metricx_formatted_tokens']<=config['reward']['input_limit_including_eos']
            assert all(math.isfinite(b[k]) for k in ('metricx_raw','reward','advantage'))
    assert logs[-1]['optimizer_updates']+logs[-1]['zero_variance_groups']==count
    assert result['native_precision_round_trip_exact'] and result['base_hash_unchanged']
    assert result['reload_greedy_tokens_equal'] and abs(result['reload_loss_difference'])<=1e-5
    if mode=='smoke':
        assert result['smoke_max_logp_difference']<=.05 and result['smoke_max_mean_logp_difference']<=.005
    return result, {'status':'PASS','seed':seed,'groups':count,'complete_candidates':count*4,
                    'order_recomputed_from_seed':True,'actual_LR_schedule_verified':True,
                    'native_reload_verified':True,'run_manifest_sha256':sha(run/'run-manifest.json')}


def final_audit(run, report, seed):
    result, audit=training_audit(run,seed,'train')
    check_manifest(report)
    rows=json.loads((report/'comparison.local.json').read_text())
    baseline=json.loads((SEED42_REPORT/'comparison.local.json').read_text())
    fields=('segment_id','group_id','source','reference','S','S_COMET','deepseek','deepseek_COMET')
    assert len(rows)==200 and [[r[k] for k in fields] for r in rows]==[[r[k] for k in fields] for r in baseline]
    selected=min(result['checkpoints'],key=lambda c:(c['valid_MetricX'],c['step']))
    assert selected['step']==result['selected_step']
    assert [c['step'] for c in result['checkpoints']]==[250,500,750,1003]
    for cp in result['checkpoints']:
        assert sha(ROOT/cp['path']/'adapters.safetensors')==cp['sha256']
        valid=json.loads((run/f"outputs/valid_step_{cp['step']:04d}.local.json").read_text())['rows']
        assert len(valid)==200
        assert [(r['segment_id'],r['group_id']) for r in valid]==[(r['segment_id'],r['group_id']) for r in baseline]
        assert abs(sum(r['MetricX'] for r in valid)/200-cp['valid_MetricX'])<1e-10
        if cp['step']==selected['step']:
            assert [r['raw_text'].strip() for r in valid]==[r['G'] for r in rows]
            assert all(r['stop_reason']!='max_tokens' and r['raw_text'].strip() for r in valid)
    refs=[r['reference'] for r in rows];texts=[r['G'] for r in rows]
    metrics={'COMET':sum(r['G_COMET'] for r in rows)/200,
             'BLEU':BLEU(tokenize='zh',effective_order=False).corpus_score(texts,[refs]).score,
             'chrF':CHRF(word_order=0).corpus_score(texts,[refs]).score}
    summary=json.loads((report/'summary.json').read_text())
    for metric,value in metrics.items():assert abs(value-summary['aggregate_metrics'][metric]['G'])<1e-8
    return {**audit,'records':200,'selected_step':selected['step'],'metrics':metrics,
            'report_manifest_sha256':sha(report/'analysis-manifest.json'),'test_challenge':'NOT_USED'}


def aggregate():
    records=[]
    for seed in (42,43,44):
        report=SEED42_REPORT if seed==42 else ROOT/f'reports/grpo-half-lr-seed{seed}-20260927'
        check_manifest(report)
        s=json.loads((report/'summary.json').read_text())
        rows=json.loads((report/'comparison.local.json').read_text())
        assert len(rows)==200
        scores=np.array([r['G_COMET'] for r in rows])
        records.append({'seed':seed,'selected_step':s['results']['G']['selected_step'],
                        **{m:s['aggregate_metrics'][m]['G'] for m in ('COMET','BLEU','chrF')},
                        'COMET_p10':float(np.quantile(scores,.1)),'COMET_below_0p7':int(sum(scores<.7)),
                        'COMET_below_0p8':int(sum(scores<.8)),
                        'format_risk_records':s['diagnostics']['G']['format_risk_records'],
                        'report_manifest_sha256':sha(report/'analysis-manifest.json')})
    ds=json.loads((ROOT/'reports/sft-v2-next-stage-queue-20260924/rank32-deepseek-ten-round-readback.json').read_text())['ten_round_statistics']
    stats={m:{'mean':float(np.mean([r[m] for r in records])),
              'sample_sd':float(np.std([r[m] for r in records],ddof=1)),
              'min':min(r[m] for r in records),'max':max(r[m] for r in records),
              'difference_vs_DeepSeek_ten_mean':float(np.mean([r[m] for r in records]))-ds[m]['mean']} for m in ('COMET','BLEU','chrF')}
    return {'status':'PASS','scope':'THREE_GRPO_SEEDS_CONDITIONAL_ON_ONE_FIXED_SFT_DEVELOPMENT_ONLY',
            'seeds':records,'seed_statistics':stats,'DeepSeek_ten_round_statistics':ds,
            'both_primary_means_above_DeepSeek_ten_mean_count':sum(r['COMET']>ds['COMET']['mean'] and r['BLEU']>ds['BLEU']['mean'] for r in records),
            'limitations':['Three selected-checkpoint runs on reused development data; no independent test claim.',
                           'Same 200 items across seeds are not 600 independent evaluation items.',
                           'COMET bands and syntax flags are diagnostics, not human-certified error rates.',
                           'GRPO seed variability and DeepSeek inference variability are different sources of variation.'],
            'test_challenge':'NOT_USED','archive':'PENDING'}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['preflight','smoke','final','aggregate'],required=True)
    parser.add_argument('--seed',type=int,choices=[43,44])
    parser.add_argument('--run',type=Path)
    parser.add_argument('--report',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    assert not args.output.exists(), 'Use a new output'
    if args.mode=='preflight':result=preflight()
    elif args.mode=='aggregate':result=aggregate()
    elif args.mode=='smoke':_,result=training_audit(args.run.resolve(),args.seed,'smoke')
    else:result=final_audit(args.run.resolve(),args.report.resolve(),args.seed)
    write_json(args.output,{'utc':utc(),**result});print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':main()
