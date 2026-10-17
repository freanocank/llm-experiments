"""Select illustrative positive/negative and literal-risk cases; never a quality-error rate."""
import re
import random
from independent_replay_support_20261004 import *

def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    cases=[]
    for split in ['dev200','regression300']:
        rows=read(REPORT/f'{split}.comparison.json');selected={}
        def add(row,why):selected.setdefault(row['segment_id'],{'split':split,**row,'selection_reasons':[]})['selection_reasons'].append(why)
        scoreable=[r for r in rows if r['COMET']['mixed'] is not None and r['COMET']['batch2_dpo'] is not None]
        ranked=sorted(scoreable,key=lambda r:(r['COMET']['mixed']-r['COMET']['batch2_dpo'],r['segment_id']))
        for r in ranked[:3]:add(r,'lowest3 paired COMET deltas versus pure DPO')
        for r in ranked[-3:]:add(r,'highest3 paired COMET deltas versus pure DPO')
        for r in rows:
            if re.search(r'@[A-Za-z_0-9]+!',r['source']):add(r,'all source icon rows, independently of score')
            if r['checks']['mixed']['large_dynamic_repetition'] or not r['translations']['mixed']:add(r,'all new large repetition/empty rows')
        for r in random.Random(20261004).sample(rows,2):add(r,'two fixed random examples per population')
        for r in selected.values():
            r.update(assistant_review='PENDING',human_gold=False,delta_COMET=None if r['COMET']['mixed'] is None else r['COMET']['mixed']-r['COMET']['batch2_dpo'])
            cases.append(r)
    save(REPORT/'selected-cases.json',{'status':'SELECTED_AWAITING_SOURCE_READING','protocol':item(QUEUE/'case-selection-protocol.json'),'rows':cases},exclusive=True)
    for i,r in enumerate(cases,1):
        print({'index':i,'split':r['split'],'segment_id':r['segment_id'],'reasons':r['selection_reasons'],'delta_COMET':r['delta_COMET']})
        for key,text in [('source',r['source']),('reference',r['reference']),('pure DPO',r['translations']['batch2_dpo']),('mixed',r['translations']['mixed']),('DS1',r['translations']['DS_01'])]:print(key,text)

if __name__=='__main__':main()
