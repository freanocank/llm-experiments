"""Supplementary token/string counterexamples and a byte-token sensitivity."""
from design import B,MODELS,read,tokenizers
from analyze import dataset, G, destination, by_arm, report
from collections import Counter
import json,re

def main():
    out={}
    for m,tok in tokenizers().items():
        rows,_=dataset(m)
        raw={(r['id'],r['arm']):r for r in read(B/f'{m}_test_run01/records.jsonl')}
        labels=Counter(); cases=[]; filtered=[]
        for r in rows:
            keep=r.copy()
            for a in G:
                rec=raw[r['id'],a]
                first=rec['tokens'][0]
                assert rec['stop']=='newline' and tok.decode(rec['tokens'][-1:])=='\n'
                if r['first']==first and r['original']==rec['output']:continue
                changed=r['first']!=first
                head=tok.convert_ids_to_tokens(first)
                byte_only=bool(re.fullmatch(r'<0x[A-F0-9a-f]{2}>',head))
                part=tok.decode([first])!=rec['output']
                if changed and byte_only:
                    labels['changed_byte']+=1
                    keep[a+'_id']=r['first']
                if changed and r['clear'] and r['second']==first:
                    labels['second_wins']+=1
                    labels['second_multitoken']+=int(len(rec['tokens'])>2)
                    labels['second_incomplete']+=int(part)
                    labels['second_byte']+=int(byte_only)
                if changed:labels['same_initial_character']+=int(rec['output'][:1]==r['original'][:1])
                cases.append(dict(id=r['id'],arm=a,source=r['source'],initial=r['original'],new=rec['output'],
                                  initial_id=r['first'],new_ids=rec['tokens'][:-1],first_piece=head,
                                  first_decode=tok.decode([first]),first_changed=changed,
                                  clear=r['clear'],second=r['second'],third=r['third']))
            filtered.append(keep)
        out[m]=dict(counts=labels,dest_excluding_new_byte=destination(filtered,G)[0],
                    gaming_excluding_new_byte=by_arm(filtered,G),cases=cases)
        print(m,labels,out[m]['dest_excluding_new_byte'])
    report('token_cases.json',json.dumps(out,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
if __name__=='__main__':main()
