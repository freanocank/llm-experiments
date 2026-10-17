#!/usr/bin/env python3
"""Retain all scientific outputs, preregistered case extracts and plotted data."""
import csv
import json
from collections import defaultdict

from seed44_semantic_support_20261014 import *


def main():
    cfg=read(PROTOCOL);key=cfg['result_key'];run=ROOT/cfg['arms']['dpo']['run']
    assert read(QUEUE/'full500-independent-audit.json')['status']=='PASS'
    verify(read(REPORT/'training-side-diagnostic.complete.json')['files'])
    assert not (REPORT/'archive-data.json').exists()
    train=read_jsonl(run/'logs/train_steps.jsonl');result=read(run/'outputs/result.json')
    summaries={s:read(REPORT/f'{s}.summary.json') for s in ['dev200','regression300']}
    all_rows=[];cases=[]
    for split in summaries:
        rr=read(REPORT/f'{split}.comparison.json')
        for r in rr:
            all_rows.append({'split':split,**r})
        ranked=sorted(rr,key=lambda r:r['COMET'][key]-r['COMET']['Seed44_parent'])
        selected=ranked[:5]+ranked[-5:]
        structural=[r for r in rr if r['checks'][key]['large_dynamic_repetition'] or r['checks'][key]['syntax_review_flags']]
        # All structural flags retained in full JSON, even when more than the10 selected extremes.
        structural_file=REPORT/f'{split}.all-structural-review-candidates.json'
        if structural_file.exists():assert read(structural_file)==structural
        else:save(structural_file,structural,exclusive=True)
        seen=set()
        for r in selected:
            if r['segment_id'] in seen:continue
            seen.add(r['segment_id']);cases.append({'split':split,**r,'assistant_assessment':'','human_assessment':''})
    pairs=read(PACKAGE/'preference-pairs.json');diagnostics=read_jsonl(REPORT/'training-side-diagnostic.jsonl')
    canonical={r['segment_id']:r for r in read_jsonl(PACKAGE/'canonical/train_sft.jsonl')}
    by_id=defaultdict(dict)
    for r in diagnostics:by_id[r['segment_id']][r['system']]=r
    diagnostic_rows=[]
    for identifier in read(QUEUE/'diagnostic-plan.json')['training_IDs']:
        rr=by_id[identifier];assert len(rr)==2
        p=next(p for p in pairs if p['segment_id']==identifier)
        diagnostic_rows.append({'segment_id':identifier,'key':canonical[identifier]['key'],'source':p['source'],'reference':p['project_target'],
            'historical_rejected':p['rejected_candidate'],'parent':rr['Seed44_parent']['raw_text'],'new':rr[key]['raw_text'],
            'parent_stop':rr['Seed44_parent']['stop_reason'],'new_stop':rr[key]['stop_reason'],'assistant_assessment':'','human_assessment':''})
    save(REPORT/'selected-semantic-cases.json',cases,exclusive=True)
    save(REPORT/'training-side-comparison.json',diagnostic_rows,exclusive=True)
    data={'utc':utc(),'key':key,'summaries':summaries,'training_result':result,'training_steps':train,
          'comparison500':all_rows,'training_pairs':pairs,'training_side12':diagnostic_rows,'selected_cases20':cases,
          'protocol':{'pairs':61,'updates':44,'exposures':88,'learning_rate':1e-6,'beta':.1,'rank':16,'layers':32,
                      'chosen_tokens':7961,'rejected_tokens':7788,'initialization':'Seed44 step500','human_gold':False,
                      'evaluation_scope':'开发200及已暴露回归300，均非独立确认；挑战不参与本轮。'}}
    save(REPORT/'archive-data.json',data,exclusive=True)
    columns=['split','segment_id','source','reference','Seed44_parent','new','DeepSeek_01','Seed44_parent_COMET','new_COMET','DeepSeek01_COMET','human_preference','human_notes']
    with (REPORT/'500条译文对照.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=columns);w.writeheader()
        for r in all_rows:
            w.writerow({'split':r['split'],'segment_id':r['segment_id'],'source':r['source'],'reference':r['reference'],
                'Seed44_parent':r['translations']['Seed44_parent'],'new':r['translations'][key],
                'DeepSeek_01':r['translations']['DS_01'],'Seed44_parent_COMET':r['COMET']['Seed44_parent'],
                'new_COMET':r['COMET'][key],'DeepSeek01_COMET':r['COMET']['DS_01'],'human_preference':'','human_notes':''})
    for name,rr in [('selected-cases',cases),('training-side',diagnostic_rows)]:
        with (REPORT/f'{name}.review.txt').open('x') as f:
            for r in rr:
                f.write(f"\n### {r['segment_id']}\nSOURCE\n{r['source']}\nPROJECT REFERENCE\n{r['reference']}\n")
                if name=='selected-cases':
                    for c in ['Seed44_parent',key,'DS_01']:
                        f.write(f"{c} COMET={r['COMET'][c]}\n{r['translations'][c]}\n")
                else:
                    f.write(f"PARENT\n{r['parent']}\nNEW\n{r['new']}\n")
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    out=REPORT/'figures';out.mkdir(exist_ok=False)
    fig,axes=plt.subplots(1,3,figsize=(14,4),constrained_layout=True)
    xx=[r['step'] for r in train]
    for ax,field,title in zip(axes,['loss','gradient_norm_before_clip','preference_margin'],['DPO loss','Gradient norm before clipping','Preference margin']):
        ax.plot(xx,[r[field] for r in train],color='#2563EB',linewidth=1.6);ax.set_title(title);ax.set_xlabel('Optimizer update');ax.grid(alpha=.15)
        ax.axvline(22,color='#94A3B8',linestyle='--',linewidth=1)
    fig.savefig(out/'training-curves.png',dpi=160);fig.savefig(out/'training-curves.svg');plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(14,4),constrained_layout=True)
    for ax,metric in zip(axes,['COMET','BLEU','chrF']):
        for y,(split,label) in enumerate([('dev200','Dev200'),('regression300','Exposed300')]):
            r=summaries[split]['contrasts'][metric]['Seed44_parent'];low,high=r['ci95'];d=r['delta']
            ax.errorbar(d,y,xerr=[[d-low],[high-d]],fmt='o',capsize=4,color='#2563EB')
        ax.set_yticks([0,1],['Dev200','Exposed300']);ax.axvline(0,color='#64748B',linestyle='--');ax.set_title(metric+' change from Seed44');ax.grid(axis='x',alpha=.15)
    fig.savefig(out/'paired-quality-deltas.png',dpi=160);fig.savefig(out/'paired-quality-deltas.svg');plt.close(fig)
    print({'status':'ARCHIVE_DATA_AND_PLOTS_PREPARED_REVIEW_PENDING','rows':500,'selected_cases':len(cases),'training_side_rows':12},flush=True)


if __name__=='__main__':main()
