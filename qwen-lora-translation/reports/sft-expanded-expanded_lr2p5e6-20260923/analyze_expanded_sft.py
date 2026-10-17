#!/usr/bin/env python3
"""Complete-pair development comparison for expanded-data SFT attempts."""
import argparse
import json
from pathlib import Path
import shutil
import numpy as np
from analyze_sft_ablation import paired_metrics, verify_run
from grpo_client import RewardClient
from sft_support import read_jsonl, sha, write_json, utc


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs',nargs='+',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    output=args.output.resolve()
    if output.exists():raise ValueError('Use a new analysis version')
    old_path=root/'reports/validation-2026-09-22-v2/comparison.local.json'
    original=json.loads(old_path.read_text())
    canonical=read_jsonl(root/'data/prepared/ek2-real-v0.1/canonical/valid.jsonl')
    ids=[(r['segment_id'],r['group_id']) for r in original]
    if len(ids)!=200 or ids!=[(r['segment_id'],r['leakage_group_id']) for r in canonical]:
        raise ValueError('Validation identities differ')
    if [(r['source'],r['reference']) for r in original]!=[(r['source'],r['target']) for r in canonical]:
        raise ValueError('Validation source or reference differs')
    sources,raw,results,logs={},{},{},{}
    for run in args.runs:
        run=run.resolve();manifest,result=verify_run(root,run)
        arm=result['arm']
        protocol=json.loads((run/'inputs/frozen_protocol.json').read_text())
        if arm in raw or result['status']!='PASS' or result['steps']!=protocol['train_count']:
            raise ValueError('Incomplete or duplicate arm')
        selected=min(result['checkpoints'],key=lambda c:(c['loss'],c['step']))
        if selected['step']!=result['selected_step'] or selected['path']!=result['selected_adapter']:
            raise ValueError('Selection rule violated')
        if sha(root/selected['path']/'adapters.safetensors')!=selected['sha256']:
            raise ValueError('Adapter hash changed')
        if not result['reload_greedy_equal'] or abs(result['reload_loss_difference'])>1e-5 or not result['base_weight_unchanged']:
            raise ValueError('Reload or base integrity failed')
        rows=read_jsonl(run/'outputs/translations.local.jsonl')
        if [(r['segment_id'],r['group_id']) for r in rows]!=ids:raise ValueError('Incomplete/misaligned outputs')
        steps=read_jsonl(run/'logs/train_steps.jsonl')
        if len(steps)!=result['steps'] or sum(r['supervised_tokens'] for r in steps)!=result['supervised_tokens_seen']:
            raise ValueError('Training accounting mismatch')
        if [r['segment_id'] for r in steps]!=json.loads((run/'inputs/training_order.json').read_text())['ids']:
            raise ValueError('Training order mismatch')
        raw[arm],results[arm],logs[arm]=rows,result,steps
        sources[arm]={'run':str(run.relative_to(root)),'manifest_sha256':sha(run/'run-manifest.json')}
    output.mkdir(parents=True)
    write_json(output/'analysis-started.json',{'utc':utc(),'sources':sources})
    client=RewardClient(root,output/'comet_worker.log','mps')
    try:
        for arm,rows in raw.items():
            response=client.request(op='score',lexical_metrics=True,samples=[{'src':old['source'],'ref':old['reference'],'mt':r['raw_text'].strip()} for old,r in zip(original,rows)])
            if len(response['scores'])!=200:raise ValueError('Missing score; no partial mean')
            for row,value in zip(rows,response['scores']):row['COMET']=value
            write_json(output/f'{arm}_scores.local.json',rows)
            print(json.dumps({'arm':arm,'COMET':float(np.mean(response['scores'])),'BLEU':response['BLEU'],'chrF':response['chrF']}),flush=True)
    finally:client.close()
    texts={k:[r[k] for r in original] for k in ('base','sft','deepseek')}
    scores={k:np.array([r[k+'_COMET'] for r in original]) for k in texts}
    for arm,rows in raw.items():
        texts[arm]=[r['raw_text'].strip() for r in rows]
        scores[arm]=np.array([r['COMET'] for r in rows])
    aggregate,boot,signatures,groups,_=paired_metrics(texts,scores,original)
    contrasts={}
    for arm in raw:
        for reference in ('base','sft','deepseek'):
            contrasts[arm+'_minus_'+reference]={metric:{'delta':values[arm]-values[reference],
                'paired_group_bootstrap_95_percent':np.quantile(boot[metric][arm]-boot[metric][reference],[.025,.975]).tolist()}
                for metric,values in aggregate.items()}
    comparison=[]
    for i,old in enumerate(original):
        row=dict(old)
        for arm in raw:
            row[arm]=texts[arm][i];row[arm+'_COMET']=float(scores[arm][i])
        comparison.append(row)
    summary={'scope':'EXPLORATORY_VALIDATION_NOT_FINAL_TEST','records':200,'groups':groups,
        'aggregate_metrics':aggregate,'contrasts':contrasts,'results':results,'sources':sources,'signatures':signatures,
        'reference_sha256':sha(old_path),'bootstrap':{'unit':'leakage_group','resamples':2000,'seed':42,'multiplicity_adjustment':False},
        'both_validation_means_exceed_deepseek':{arm:all(aggregate[m][arm]>aggregate[m]['deepseek'] for m in ('COMET','BLEU')) for arm in raw},
        'limitations':['Validation selected checkpoint and has been inspected repeatedly','Dataset size and optimization budget both increase',
                      'References and QE filtering are not human certification','No final test or challenge generation occurred']}
    write_json(output/'summary.json',summary)
    write_json(output/'comparison.local.json',comparison)
    write_json(output/'training_steps.json',logs)
    for name in ('analyze_expanded_sft.py','analyze_sft_ablation.py','grpo_client.py','grpo_reward_worker.py','grpo_rewards.py','sft_support.py'):
        shutil.copyfile(root/'scripts'/name,output/name)
    write_json(output/'analysis-manifest.json',{'utc':utc(),'files':[{'path':p.name,'sha256':sha(p)} for p in sorted(output.iterdir()) if p.is_file()]})
    print(json.dumps({'metrics':aggregate,'both_above':summary['both_validation_means_exceed_deepseek']},ensure_ascii=False),flush=True)


if __name__=='__main__':main()
