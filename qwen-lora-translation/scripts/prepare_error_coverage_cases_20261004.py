"""Preregistered, bounded descriptive review selection; improvements and regressions."""
import hashlib
from error_coverage_support_20261004 import *


def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    selected=[]
    for split in ['dev200','regression300']:
        rows=read(REPORT/(split+'.comparison.json'));seen=set()
        def add(row,reason):
            if row['segment_id'] in seen:return
            seen.add(row['segment_id']);selected.append({'split':split,'selection_reason':reason,**row,'assistant_review':'PENDING','human_review':'NOT_RUN'})
        ranked=sorted(rows,key=lambda r:hashlib.sha256(('error-review42:'+r['segment_id']).encode()).hexdigest())
        for row in ranked[:8]:add(row,'deterministic8_sha42')
        valid=[r for r in rows if r['COMET']['expanded58_dpo'] is not None]
        delta=lambda r:r['COMET']['expanded58_dpo']-r['COMET']['batch2_dpo']
        for row in sorted(valid,key=lambda r:(-delta(r),r['segment_id']))[:2]:add(row,'top2_COMET_gain_not_gold')
        for row in sorted(valid,key=lambda r:(delta(r),r['segment_id']))[:2]:add(row,'top2_COMET_drop_not_gold')
        structurals=[r for r in ranked if r['checks']['expanded58_dpo']['syntax_review_flags'] or r['checks']['expanded58_dpo']['large_dynamic_repetition']]
        for row in structurals[:3]:add(row,'first3_sha42_structural_flag_not_truth')
    save(REPORT/'selected-cases.json',{'status':'SELECTED_AWAITING_FULL_TEXT_REVIEW','selection_before_output_reading':item(QUEUE/'case-review-plan.json'),'rows':selected,'all_negatives_retained':True,'population_error_rate':False},exclusive=True)
    print({'selected_cases':len(selected)},flush=True)

if __name__=='__main__':main()
