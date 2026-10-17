"""Select illustrative semantic harms and benefits; never choose an endpoint."""
import argparse
import hashlib
import re
from semantic_dpo_support_v2_20260928 import *

def main(split):
    rows=read(REPORT/f'{split}.comparison.json'); selected={}
    changed=[r for r in rows if r['translations']['sft']!=r['translations']['dpo']]
    def add(row,reason):
        entry=selected.setdefault(row['segment_id'],{'row':row,'selection_reasons':[]})
        entry['selection_reasons'].append(reason)
    # All changed structural risk records, not only high-scoring examples.
    for row in rows:
        for arm in ['sft','dpo']:
            flag=row['checks'][arm]
            if flag['syntax_review_flags'] or flag['large_dynamic_repetition']:
                add(row,'structural_review_'+arm)
    scored=[r for r in changed if all(r['COMET'][a] is not None for a in ['sft','dpo'])]
    scored.sort(key=lambda r:r['COMET']['dpo']-r['COMET']['sft'])
    for row in scored[:3]:add(row,'largest_COMET_decrease')
    for row in scored[-3:]:add(row,'largest_COMET_increase')
    semantic=[r for r in changed if re.search(r'\b(not|never|unless|without|only|because|you|their|instead|although)\b',r['source'],re.I)]
    semantic.sort(key=lambda r:hashlib.sha256(('semantic-case42:'+r['segment_id']).encode()).hexdigest())
    for row in semantic[:6]:add(row,'semantic_cue_fixed_hash_subset')
    compact=[]
    for selected_row in selected.values():
        row=selected_row['row']
        compact.append({'selection_reasons':selected_row['selection_reasons'],'segment_id':row['segment_id'],
            'source':row['source'],'reference':row['reference'],
            'translations':{a:row['translations'][a] for a in ['sft','dpo','G_parent','DS_01']},
            'COMET':{a:row['COMET'][a] for a in ['sft','dpo','G_parent','DS_01']},
            'model_review':'PENDING','human_review':'NOT_RUN'})
    save(REPORT/f'{split}.case-candidates.json',{'selection':'All structural flags + top/bottom3 COMET changed pairs + six fixed-hash source-cue changed pairs. Illustrative enriched examples, not error-rate estimation.',
        'changed_output_rows':len(changed),'rows':compact,'endpoint_selection_changed':False},exclusive=True)
    print('Saved',len(compact),'illustrative cases')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--split',choices=['dev200','regression300'],required=True);main(p.parse_args().split)
