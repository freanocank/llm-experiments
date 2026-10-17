"""Execute preregistered case selection; never turn model labels into gold."""
from retention_support_v2_20260929 import *

def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    for split in ['dev200','regression300']:
        rows=read(REPORT/f'{split}.comparison.json')
        previous=read(PREVIOUS_REPORT/f'{split}.case-review.json')['rows']
        oldmap={r['segment_id']:r for r in previous};reasons={}
        def add(sid,reason):reasons.setdefault(sid,[]).append(reason)
        for sid in oldmap:add(sid,'prior_illustrative_case')
        for r in rows:
            flags=r['checks']['anchored']
            if flags['syntax_review_flags'] or flags['large_dynamic_repetition']:add(r['segment_id'],'new_structure_review')
        changed=[r for r in rows if r['translations']['anchored']!=r['translations']['dpo']]
        scored=[r for r in changed if r['COMET']['anchored'] is not None and r['COMET']['dpo'] is not None]
        order=sorted(scored,key=lambda r:(r['COMET']['anchored']-r['COMET']['dpo'],r['segment_id']))
        for r in order[:3]:add(r['segment_id'],'bottom3_COMET_change')
        for r in order[-3:]:add(r['segment_id'],'top3_COMET_change')
        selected=[]
        for r in rows:
            if r['segment_id'] not in reasons:continue
            keys=['sft','dpo','anchored','DS_01']
            selected.append({'segment_id':r['segment_id'],'source':r['source'],'reference':r['reference'],
                'translations':{k:r['translations'][k] for k in keys},'COMET':{k:r['COMET'][k] for k in keys},
                'same_as_dpo':r['translations']['anchored']==r['translations']['dpo'],
                'same_as_sft':r['translations']['anchored']==r['translations']['sft'],
                'reasons':reasons[r['segment_id']],'new_structure_flags':r['checks']['anchored'],
                'previous_assistant_review':oldmap.get(r['segment_id'],{}).get('model_review'),
                'assistant_review':'PENDING','human_review':'NOT_RUN'})
        save(REPORT/f'{split}.case-candidates.json',{'utc':utc(),'source':item(REPORT/f'{split}.comparison.json'),
            'plan':item(QUEUE/'case-review-plan.json'),'population':len(rows),'changed_vs_DPO':len(changed),
            'selected':len(selected),'rows':selected,'selection_does_not_change_endpoint':True},exclusive=True)
    cfg=read(PROTOCOL);resources=[]
    for a,sp in cfg['arms'].items():
        run=ROOT/sp['run'];r=read(run/'outputs/result.json');fit=read(run/'outputs/training-pair-fit.json')
        resources.append({'arm':a,'steps':r['steps'],'chosen_tokens':r['chosen_tokens'],'rejected_tokens':r['optimized_rejected_tokens'],
            'initial_valid_loss':r['initial_valid_loss'],'final_valid_loss':r['final_valid_loss'],
            'update_seconds_excludes_validation':r['update_seconds'],'peak_metal_GB':r['peak_metal_gb'],
            'positive_training_margins':fit['positive_margins'],'both_training_likelihoods_lower':fit['both_likelihoods_lower'],
            'training_pair_fit_is_not_generalization':True})
    save(REPORT/'training-fit-and-resources.json',{'arms':resources,'source_protocol':item(PROTOCOL)},exclusive=True)

if __name__=='__main__':main()
