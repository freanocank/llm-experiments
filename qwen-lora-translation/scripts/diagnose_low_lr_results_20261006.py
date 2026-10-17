"""Descriptive full-result contributions; never filter scoring or select endpoints."""
from collections import Counter, defaultdict
from error_coverage_low_lr_support_20261006 import *


def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    cfg=read(PROTOCOL);result={'scope':'POSTHOC_DESCRIPTIVE_NO_RESELECTION','splits':{}}
    for split in ['dev200','regression300']:
        rows=read(REPORT/(split+'.comparison.json'));groups=defaultdict(list)
        for row in rows:groups[row['group_id']].append(row)
        def delta(row):
            a,b=row['COMET']['lower_lr58_dpo'],row['COMET']['expanded58_dpo']
            return a-b if a is not None and b is not None else None
        valid=[r for r in rows if delta(r) is not None]
        ranked=sorted(valid,key=lambda r:(delta(r),r['segment_id']))
        net=sum(delta(r) for r in valid)
        contributions=[{'segment_id':r['segment_id'],'delta':delta(r),'contribution_to_mean_delta':delta(r)/len(rows),
            'signed_share_of_net_delta':delta(r)/net if net else None,'texts_changed':r['translations']['lower_lr58_dpo']!=r['translations']['expanded58_dpo']} for r in ranked]
        result['splits'][split]={'rows':len(rows),'changed_texts':sum(r['translations']['lower_lr58_dpo']!=r['translations']['expanded58_dpo'] for r in rows),
            'same_texts':sum(r['translations']['lower_lr58_dpo']==r['translations']['expanded58_dpo'] for r in rows),
            'COMET_direction_counts':dict(Counter('higher' if delta(r)>0 else 'lower' if delta(r)<0 else 'identical' for r in valid)),
            'source_module_counts':dict(Counter(r['module'] for r in rows)),
            'mean_COMET_delta':net/len(rows) if len(valid)==len(rows) else None,
            'all_row_contributions':contributions,
            'group_contributions':[{'group_id':g,'rows':len(rr),'mean_delta':sum(delta(r) for r in rr)/len(rr) if all(delta(r) is not None for r in rr) else None} for g,rr in sorted(groups.items())],
            'interpretation':'Posthoc scores and changes, not human error rates, semantic labels or grounds for removing rows.'}
    pairs=read(PACKAGE/'preference-pairs.json');origins={p['segment_id']:p['coverage_origin'] for p in pairs}
    result['training_fit']={}
    for key,run in [('high',ROOT/cfg['paired_control']['run']),('low',ROOT/cfg['arms']['dpo']['run'])]:
        fit=read(run/'outputs/training-pair-fit.json');rr=fit['rows']
        result['training_fit'][key]={origin:{'rows':len(z),'positive_margins':sum(r['preference_margin']>0 for r in z),
            'mean_chosen_change':sum(r['chosen_change'] for r in z)/len(z),'mean_rejected_change':sum(r['rejected_change'] for r in z)/len(z),
            'both_likelihoods_lower':sum(r['chosen_change']<0 and r['rejected_change']<0 for r in z)} for origin in ['legacy44','new14'] if (z:=[r for r in rr if origins[r['segment_id']]==origin])}
    save(REPORT/'score-sensitivity-and-fit.json',result,exclusive=True)
    print({s:{k:v for k,v in d.items() if k in ['changed_texts','same_texts','mean_COMET_delta']} for s,d in result['splits'].items()})


if __name__=='__main__':main()
