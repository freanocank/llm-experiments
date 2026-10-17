#!/usr/bin/env python3
"""Independent, immutable COMET preview of a completed validation checkpoint."""
import argparse
import json
from pathlib import Path
import shutil
import numpy as np
from grpo_client import RewardClient
from analyze_sft_ablation import paired_metrics
from sft_support import sha, write_json, utc


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--validation',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    output=args.output.resolve();output.mkdir(exist_ok=False)
    original_path=root/'reports/validation-2026-09-22-v2/comparison.local.json'
    original=json.loads(original_path.read_text())
    digest=sha(args.validation);raw=json.loads(args.validation.read_text());rows=raw['rows']
    if len(rows)!=200 or [(r['segment_id'],r['group_id']) for r in rows]!=[(r['segment_id'],r['group_id']) for r in original]:
        raise ValueError('Incomplete checkpoint validation')
    shutil.copyfile(args.validation,output/'validation_snapshot.local.json')
    client=RewardClient(root,output/'comet_worker.log','mps')
    try:
        response=client.request(op='score',lexical_metrics=True,samples=[{'src':o['source'],'ref':o['reference'],'mt':r['raw_text'].strip()} for o,r in zip(original,rows)])
    finally:client.close()
    if len(response['scores'])!=200 or abs(response['BLEU']-raw['BLEU'])>1e-8 or sha(args.validation)!=digest:
        raise ValueError('Checkpoint source or scoring coverage differs')
    comparison=[]
    for old,row,value in zip(original,rows,response['scores']):
        comparison.append({**old,'candidate':row['raw_text'].strip(),'candidate_COMET':value,'candidate_MetricX':row['MetricX']})
    texts={a:[r[a] for r in comparison] for a in ('base','sft','deepseek','candidate')}
    scores={a:np.array([r[a+'_COMET'] for r in comparison]) for a in texts}
    aggregate,bootstrap,signatures,groups,_=paired_metrics(texts,scores,comparison)
    contrasts={b:{m:{'delta':v['candidate']-v[b],
        'paired_group_bootstrap_95_percent':np.quantile(bootstrap[m]['candidate']-bootstrap[m][b],[.025,.975]).tolist()}
        for m,v in aggregate.items()} for b in ('sft','deepseek')}
    result={'utc':utc(),'scope':'INTERMEDIATE_VALIDATION_PREVIEW_NOT_SELECTED_OR_FINAL_TEST',
        'step':raw['step'],'records':200,'groups':groups,'metrics':aggregate,'contrasts':contrasts,
        'input_sha256':digest,'reference_sha256':sha(original_path),'signatures':signatures,
        'checkpoint_selection_unchanged':'Lowest validation MetricX after all predeclared checkpoints',
        'bootstrap':'2000 paired leakage-group resamples, seed42, unadjusted descriptive 95% intervals'}
    write_json(output/'summary.json',result);write_json(output/'comparison.local.json',comparison)
    for name in ('score_metricx_checkpoint.py','grpo_client.py','grpo_reward_worker.py','grpo_rewards.py','sft_support.py','analyze_sft_ablation.py'):
        shutil.copyfile(root/'scripts'/name,output/name)
    write_json(output/'manifest.json',{'files':[{'path':p.name,'sha256':sha(p)} for p in sorted(output.iterdir()) if p.is_file()]})
    print(json.dumps({'step':raw['step'],'metrics':aggregate,'contrasts':contrasts},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
