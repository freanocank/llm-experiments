#!/usr/bin/env python3
"""Combine a new fourth SFT cell with immutable prior scores on matched rows."""
import json
from pathlib import Path
import shutil
import numpy as np

from analyze_sft_ablation import paired_metrics
from sft_support import read_jsonl, sha, write_json


def verify_report(folder):
    manifest = json.loads((folder/'analysis-manifest.json').read_text())
    for item in manifest['files']:
        if sha(folder/item['path']) != item['sha256']:
            raise ValueError('Saved analysis has changed: '+item['path'])


def main():
    root = Path(__file__).resolve().parents[1]
    old = root/'reports/sft-ablation-2026-09-22'
    new = root/'reports/sft-factorial-20260922'
    if (new/'factorial-summary.json').exists():
        raise ValueError('Do not overwrite completed factorial analysis')
    verify_report(old)
    verify_report(new)
    old_summary = json.loads((old/'summary.json').read_text())
    new_summary = json.loads((new/'summary.json').read_text())
    old_rows = json.loads((old/'comparison.local.json').read_text())
    new_rows = json.loads((new/'comparison.local.json').read_text())
    if len(old_rows)!=200 or len(new_rows)!=200:
        raise ValueError('Expected all 200 validation records')
    rows = []
    for a,b in zip(old_rows, new_rows):
        if any(a[k] != b[k] for k in ['segment_id','group_id','source','reference','base','sft','deepseek']):
            raise ValueError('Historical comparison identity or inputs differ')
        rows.append({**a, **{k:v for k,v in b.items() if k.startswith('rank16_lr5e6')}})
    fields = {'base':'base','reference':'sft','rank16':'rank16','lr5e6':'lr5e6','rank16_lr5e6':'rank16_lr5e6','deepseek':'deepseek'}
    texts = {key:[r[field] for r in rows] for key,field in fields.items()}
    comet = {key:np.array([r[field+'_COMET'] for r in rows]) for key,field in fields.items()}
    aggregate, bootstrap, signatures, groups, _ = paired_metrics(texts, comet, rows)
    for report in [old_summary, new_summary]:
        for metric, arms in report['aggregate_metrics'].items():
            for arm,value in arms.items():
                if abs(aggregate[metric][arm]-value)>1e-8:
                    raise ValueError('Saved metric is not exactly reproduced')
    formulas = {
        'lower_lr_at_rank16': {'rank16_lr5e6':1, 'rank16':-1},
        'higher_rank_at_lower_lr': {'rank16_lr5e6':1, 'lr5e6':-1},
        'new_cell_minus_original': {'rank16_lr5e6':1, 'reference':-1},
        'new_cell_minus_deepseek': {'rank16_lr5e6':1, 'deepseek':-1},
        'rank_by_lr_interaction': {'rank16_lr5e6':1,'lr5e6':-1,'rank16':-1,'reference':1},
    }
    contrasts = {}
    for name, weights in formulas.items():
        contrasts[name] = {}
        for metric in aggregate:
            delta = sum(aggregate[metric][a]*w for a,w in weights.items())
            samples = sum(bootstrap[metric][a]*w for a,w in weights.items())
            contrasts[name][metric] = {'delta':delta,'paired_group_bootstrap_95_percent':np.quantile(samples,[.025,.975]).tolist()}
    steps = json.loads((old/'training_steps.json').read_text())
    steps['rank16_lr5e6'] = read_jsonl(root/'runs/2026-09-22_sft_rank16_lr5e6_01/logs/train_steps.jsonl')
    results = {**old_summary['results'], 'rank16_lr5e6':new_summary['results']['rank16_lr5e6']}
    curves = {**old_summary['loss_curves'], 'rank16_lr5e6':new_summary['loss_curves']['rank16_lr5e6']}
    summary = {'scope':'POST_HOC_FOURTH_CELL_SINGLE_SEED_VALIDATION_ONLY','records':200,'groups':groups,'results':results,'aggregate_metrics':aggregate,'contrasts':contrasts,'contrast_weights':formulas,'loss_curves':curves,'signatures':signatures,'bootstrap':new_summary['bootstrap'],'primary_new_contrast':'lower_lr_at_rank16','source_reports':{'old_manifest_sha256':sha(old/'analysis-manifest.json'),'new_manifest_sha256':sha(new/'analysis-manifest.json')},'limitations':['Fourth cell was added after viewing the other three outcomes','Single training seed; validation reused for development; no multiplicity correction','No final test/challenge generation or new DeepSeek calls','Matched examples and updates, not FLOPs or energy','Historical scores and user annotations are preserved']}
    write_json(new/'factorial-summary.json',summary)
    write_json(new/'factorial-comparison.local.json',rows)
    write_json(new/'factorial-training-steps.json',steps)
    shutil.copyfile(__file__,new/'analyze_sft_factorial.py')
    write_json(new/'factorial-manifest.json',{'files':[{'path':n,'bytes':(new/n).stat().st_size,'sha256':sha(new/n)} for n in ['factorial-summary.json','factorial-comparison.local.json','factorial-training-steps.json','analyze_sft_factorial.py']]})
    print(json.dumps({'metrics':aggregate,'contrasts':contrasts},ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
