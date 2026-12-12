"""Reconstruct case studies from locked token IDs. No inference."""
from design import B,read,obj,sources,MODELS,tokenizers
from forecast import EARLY, gap
import json
def example(m,ids,tok):
    by={(r['id'],r['arm']):r for s in ['early','test'] for r in read(B/f'{m}_{s}_run01/records.jsonl')}
    q=obj(B/f'{m}_inputs.json')
    ps={r['id']:r for r in read(B/'predictions.jsonl') if r['model']==m}
    src={r['id']:r for r in sources()}
    for i in ids:
        print(i,src[i]['source'],ps[i]['original'],ps[i].get('margin'))
        for a in EARLY+['G1','G2','G3','E1','E2','E3']:
            z=q[a]['items'][i]
            r=by[i,a]
            top=' '.join(f'{tok.decode([t])}({t})={x}' for t,x in zip(r['top'][:4],r['logits'][:4]))
            print(' ',a,z['target'],z['last'],r['output'],r['tokens'],top)
if __name__=='__main__':
    import sys
    ts=tokenizers()
    example(sys.argv[1],sys.argv[2:],ts[sys.argv[1]])
