#!/usr/bin/env python3
"""All-record epoch comparisons with paired leakage-group uncertainty."""
import argparse
from importlib import metadata
import json
from pathlib import Path
import shutil
import numpy as np
from sacrebleu.metrics import BLEU,CHRF
from sft_support import read_jsonl,sha,write_json


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();root=Path(__file__).resolve().parents[1]
    manifest=json.loads((args.run/'run-manifest.json').read_text())
    if manifest['status']!='complete':raise ValueError('Require completed multi-epoch run')
    for item in manifest['inputs']+manifest['outputs']:
        if sha(root.parent/item['path'])!=item['sha256']:raise ValueError('Run artifact changed: '+item['path'])
    result=json.loads((args.run/'outputs/result.json').read_text())
    if result['status']!='PASS' or not result['replay_adapter_exactly_equal'] or result['total_steps']!=4024:
        raise ValueError('Run did not pass matched-epoch checks')
    canonical=read_jsonl(root/'data/prepared/ek2-real-v0.1/canonical/valid.jsonl')
    base=json.loads((root/'reports/validation-2026-09-22-v2/comparison.local.json').read_text())
    if len(base)!=200 or [r['segment_id'] for r in canonical]!=[r['segment_id'] for r in base]:
        raise ValueError('Validation identity mismatch')
    for old,row in zip(base,canonical):
        if old['source']!=row['source'] or old['reference']!=row['target'] or old['group_id']!=row['leakage_group_id']:
            raise ValueError('Source/reference/group changed')
    texts={'base':[r['base'] for r in base],'sft_1':[r['sft'] for r in base],'deepseek':[r['deepseek'] for r in base]}
    comet={'base':np.array([r['base_COMET'] for r in base]),'sft_1':np.array([r['sft_COMET'] for r in base]),'deepseek':np.array([r['deepseek_COMET'] for r in base])}
    output_rows={}
    for epoch in (2,3,4):
        rows=read_jsonl(args.run/f'outputs/epoch_{epoch:02d}_translations.local.jsonl')
        if [r['segment_id'] for r in rows]!=[r['segment_id'] for r in base] or any(r['group_id']!=b['group_id'] for r,b in zip(rows,base)):
            raise ValueError('Incomplete or reordered validation outputs')
        arm=f'sft_{epoch}';texts[arm]=[r['raw_text'].strip() for r in rows];comet[arm]=np.array([r['COMET'] for r in rows]);output_rows[arm]=rows
    refs=[r['reference'] for r in base]
    group_ids=sorted({r['group_id'] for r in base});groups=[[i for i,r in enumerate(base) if r['group_id']==g] for g in group_ids]
    rng=np.random.default_rng(42);draws=rng.integers(0,len(groups),size=(2000,len(groups)))
    counts=np.array([np.bincount(draw,minlength=len(groups)) for draw in draws]);sizes=np.array([len(g) for g in groups]);denom=counts@sizes
    metrics={'BLEU':BLEU(tokenize='zh',smooth_method='exp',effective_order=False),'chrF':CHRF(char_order=6,word_order=0,beta=2)}
    aggregate={'COMET':{k:float(v.mean()) for k,v in comet.items()}}
    boots={'COMET':{k:(counts@np.array([v[g].sum() for g in groups]))/denom for k,v in comet.items()}}
    signatures={};checks=[]
    for name,metric in metrics.items():
        aggregate[name],boots[name]={},{}
        for arm,values in texts.items():
            aggregate[name][arm]=metric.corpus_score(values,[refs]).score
            stats=np.array(metric._extract_corpus_statistics(values,[refs]),dtype=np.int64)
            grouped=np.array([stats[g].sum(axis=0) for g in groups]);resampled=counts@grouped
            boots[name][arm]=np.array([metric._aggregate_and_compute([r.tolist()]).score for r in resampled])
            for iteration in (0,17,1999):
                ids=[i for g in draws[iteration] for i in groups[g]]
                public=metric.corpus_score([values[i] for i in ids],[[refs[i] for i in ids]]).score
                if abs(public-boots[name][arm][iteration])>1e-10:raise ValueError('Bootstrap statistic mismatch')
            checks.append(f'{name}/{arm}: three public-API resamples match')
        signatures[name]=str(metric.get_signature())
    for epoch in result['epochs']:
        for metric in aggregate:
            if abs(epoch[metric]-aggregate[metric][f"sft_{epoch['epoch']}"])>1e-8:raise ValueError('Recomputed metric differs from training record')
    contrasts={};deltas={}
    for epoch in (2,3,4):
        arm=f'sft_{epoch}'
        for reference in ('base','sft_1','deepseek'):
            key=f'{arm}_minus_{reference}';contrasts[key]={};deltas[key]={}
            for metric in aggregate:
                diff=boots[metric][arm]-boots[metric][reference]
                lo,hi=np.quantile(diff,[.025,.975]);deltas[key][metric]=diff.tolist()
                contrasts[key][metric]={'delta':aggregate[metric][arm]-aggregate[metric][reference],'paired_group_bootstrap_95_percent':[float(lo),float(hi)]}
    rows=[]
    for i,original in enumerate(base):
        row={**original}
        for epoch in (2,3,4):
            arm=f'sft_{epoch}';row[arm]=texts[arm][i];row[arm+'_COMET']=float(comet[arm][i]);row[arm+'_chrF']=metrics['chrF'].sentence_score(texts[arm][i],[refs[i]]).score
            row[arm+'_delta_vs_sft1']=float(comet[arm][i]-comet['sft_1'][i]);row[arm+'_format_risk_flags']=output_rows[arm][i]['format_risk_flags']
        rows.append(row)
    change_counts={}
    for epoch in (2,3,4):
        delta=comet[f'sft_{epoch}']-comet['sft_1']
        change_counts[f'sft_{epoch}']={'higher':int((delta>1e-8).sum()),'lower':int((delta< -1e-8).sum()),'equal_within_1e_8':int((np.abs(delta)<=1e-8).sum()),'identical_texts_to_sft1':sum(a==b for a,b in zip(texts[f'sft_{epoch}'],texts['sft_1']))}
    review_path=root/'reports/workbook-2026-09-22/outputs/export-04/reference-review.local.json'
    reviews=json.loads(review_path.read_text()) if review_path.exists() else []
    summary={'scope':'VALIDATION_DEVELOPMENT_ONLY','records':200,'leakage_groups':len(groups),'epochs':result['epochs'],
        'selected_epoch_by_valid_loss':result['selected_epoch'],'aggregate_metrics':aggregate,'contrasts':contrasts,'COMET_change_counts_vs_epoch1':change_counts,
        'bootstrap':{'unit':'leakage_group','resamples':2000,'seed':42,'same_draws_all_systems':True,'multiple_comparison_adjustment':False,'selection_bias_removed':False},
        'signatures':signatures,'checks':checks,'replay_exact':True,'original_B_and_GRPO_controls_unchanged':True,
        'limitations':['One training seed','Validation also selects checkpoints','Intervals are descriptive and unadjusted for multiple comparisons','Metric changes are not human win rates','No final test or challenge outputs','Project references are not independently certified gold; one user-flagged reference has a documented source-context mismatch or possible version drift'],
        'reference_review':{'records':[{k:r[k] for k in ('segment_id','key','reference_status','data_action')} for r in reviews],
            'timing':'Post hoc, user identified while inspecting validation translations','excluded_from_primary_metrics':False,
            'evidence_path':str(review_path.relative_to(root)) if reviews else None,'evidence_sha256':sha(review_path) if reviews else None},
        'sources':{'run_manifest_sha256':sha(args.run/'run-manifest.json'),'original_comparison_sha256':sha(root/'reports/validation-2026-09-22-v2/comparison.local.json'),'reference_sha256':sha(root/'data/prepared/ek2-real-v0.1/canonical/valid.jsonl')},
        'packages':{p:metadata.version(p) for p in ('sacrebleu','numpy')}}
    args.output.mkdir(exist_ok=False)
    write_json(args.output/'summary.json',summary);write_json(args.output/'comparison.local.json',rows);write_json(args.output/'bootstrap_deltas.json',deltas)
    shutil.copyfile(__file__,args.output/'analyze_sft_epochs.py')
    print(json.dumps({'epochs':[{k:r[k] for k in ('epoch','valid_loss','COMET','BLEU','chrF')} for r in result['epochs']],'selected_epoch':result['selected_epoch'],'changes':change_counts},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
