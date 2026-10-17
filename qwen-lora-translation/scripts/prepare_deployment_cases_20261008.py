"""Bounded preregistered review with fixed earlier semantic counterexamples."""
import hashlib
from deployment_error_support_20261008 import *


def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    selected=[];plan=read(QUEUE/'case-review-plan.json')
    for split in ['dev200','regression300']:
        rows=read(REPORT/(split+'.comparison.json'));seen=set()
        def add(row,reason):
            if row['segment_id'] in seen:return
            seen.add(row['segment_id']);selected.append({'split':split,'selection_reason':reason,**row,'assistant_review':'PENDING','human_review':'NOT_RUN'})
        ranked=sorted(rows,key=lambda r:hashlib.sha256(('review42:'+r['segment_id']).encode()).hexdigest())
        for row in ranked[:8]:add(row,'deterministic8_sha42')
        valid=[r for r in rows if r['COMET']['deployment53_dpo'] is not None and r['COMET']['expanded58_dpo'] is not None]
        delta=lambda r:r['COMET']['deployment53_dpo']-r['COMET']['expanded58_dpo']
        for row in sorted(valid,key=lambda r:(-delta(r),r['segment_id']))[:2]:add(row,'top2_gain_not_gold')
        for row in sorted(valid,key=lambda r:(delta(r),r['segment_id']))[:2]:add(row,'top2_drop_not_gold')
        flags=[r for r in ranked if r['checks']['deployment53_dpo']['syntax_review_flags'] or r['checks']['deployment53_dpo']['large_dynamic_repetition']]
        for row in flags[:3]:add(row,'first3_structural_candidates_not_truth')
        if split=='regression300':
            for identifier in plan['fixed_prior_regression_ids']:add(next(r for r in rows if r['segment_id']==identifier),'fixed_previous_semantic_counterexample')
    save(REPORT/'selected-cases.json',{'status':'SELECTED_AWAITING_FULL_TEXT_REVIEW','plan':item(QUEUE/'case-review-plan.json'),'rows':selected,'error_rate_claim':False},exclusive=True)
    folder=REPORT/'case-review-batches';folder.mkdir(exist_ok=False)
    for n,start in enumerate(range(0,len(selected),4),1):
        text=[]
        for i,row in enumerate(selected[start:start+4],start+1):
            text.extend([f'CASE {i} · {row["split"]} · {row["segment_id"]} · {row["selection_reason"]}',f'SOURCE: {row["source"]}',f'REFERENCE: {row["reference"]}'])
            for key in ['G_parent','batch2_dpo','expanded58_dpo','deployment53_dpo','DS_01']:
                text.append(f'{key} (COMET={row["COMET"][key]}): {row["translations"][key]}')
            text.append('')
        (folder/f'{n:02}.txt').write_text('\n'.join(text))
    print({'selected_cases':len(selected),'batches':n,'human_review':'NOT_RUN'})


if __name__=='__main__':main()
