"""Predetermined full-text review set; no scientific result is modified."""
import hashlib
from final_relation_support_20261009 import *
REPORT=ROOT/'reports/final-relation-sft-evaluation-v2-20261009'
def main():
    assert read(QUEUE/'full500-independent-audit.json')['status']=='PASS'
    chosen=[];key='relation14_sft'
    for split in ['dev200','regression300']:
        rows=read(REPORT/f'{split}.comparison.json');reasons={}
        def add(r,why):reasons.setdefault(r['segment_id'],[]).append(why)
        if all(r['COMET'][key] is not None for r in rows):
            ranked=sorted(rows,key=lambda r:(r['COMET'][key]-r['COMET']['batch2_dpo'],r['segment_id']))
            for r in ranked[:4]:add(r,'largest_COMET_drop_vs44DPO')
            for r in ranked[-4:]:add(r,'largest_COMET_gain_vs44DPO')
        for r in sorted(rows,key=lambda r:hashlib.sha256(('final-relation-review'+r['segment_id']).encode()).hexdigest())[:4]:add(r,'fixed_SHA_sample')
        raw={r['segment_id']:r for r in read_jsonl(generation_path('sft',7,split))}
        for r in rows:
            f=r['checks'][key];l=r['literal_checks'][key];g=raw[r['segment_id']]
            if f['syntax_review_flags'] or f['large_dynamic_repetition'] or l['missing_literals'] or l['added_literals'] or g['stop_reason']!='eos' or not g['raw_text'].strip():add(r,'all_structure_length_or_literal_candidates')
        for r in rows:
            if r['segment_id'] in reasons:chosen.append(dict(split=split,selection_reason=reasons[r['segment_id']],**r,assistant_review='PENDING'))
    save(REPORT/'selected-cases.json',dict(rows=chosen,count=len(chosen),policy=read(QUEUE/'evaluation-recovery-v2-plan.json')['cases_amendment'],human_gold=False),exclusive=True)
    d=REPORT/'case-review-batches';d.mkdir()
    for b in range(0,len(chosen),4):
        lines=[]
        for i,r in enumerate(chosen[b:b+4],b+1):
            lines += [f"{i}. {r['split']} {r['segment_id']} {r['selection_reason']}",'SOURCE: '+r['source'],'REFERENCE: '+r['reference']]
            for k in ['G_parent','batch2_dpo',key,'DS_01']:lines.append(k+': '+r['translations'][k])
            lines.append('COMET '+str({k:r['COMET'][k] for k in ['G_parent','batch2_dpo',key,'DS_01']}))
        (d/f'{b//4+1:02}.txt').write_text('\n'.join(lines)+'\n')
    print({'cases':len(chosen),'batches':(len(chosen)+3)//4,'review':'NOT_YET_READ'})
if __name__=='__main__':main()
