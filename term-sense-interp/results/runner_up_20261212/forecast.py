"""Fix eligibility and forecast values before any new test generation. No fitting or reference answers."""
from design import *
import math
EARLY=['A1','B1','A2','B2']
def gap(r):return r['logits'][0]-r['logits'][1]
def mean(v):return sum(v)/len(v)
def score(rs):
    a=rs[0];g=[gap(r) for r in rs]
    reason=('unstable' if len({r['output'] for r in rs})!=1 else 'empty' if not a['output'] else
            'firstvar' if len({r['tokens'][0] for r in rs})!=1 else 'tie' if min(g)<=0 else 'eligible')
    x=dict(id=a['id'],reason=reason,original=a['output'],first=a['tokens'][0])
    if reason!='eligible':return x
    assert all(r['top'][0]==x['first'] for r in rs)
    b=rs[-1];rank2=[r['top'][1] for r in rs];rank3=[r['top'][2] for r in rs]
    unique2=[r['logits'][1]>r['logits'][2] for r in rs]
    x.update(margin=-mean(g),single=-g[-1],recent=-mean(g[1::2]),entropy=mean([r['h'] for r in rs]),
             uncertainty=1-mean([r['p1'] for r in rs]),change=mean(g[::2])-mean(g[1::2]),
             consensus=len(set(rank2))==1 and all(unique2),second=rank2[-1],third=rank3[-1],
             clear=b['logits'][1]>b['logits'][2]>b['logits'][3],second_unique=unique2[-1],
             consecutive=rank2,unique2=unique2,early_gaps=g)
    return x
def predictions(m):
    folder=B/f'{m}_early_run01'
    assert sig(folder/'records.jsonl')==obj(folder/'finished.json')['sha256']
    raw={(r['id'],r['arm']):r for r in read(folder/'records.jsonl')}
    assert len(raw)==1536
    for c in sources():yield dict(model=m,**score([raw[c['id'],k] for k in EARLY]))
if __name__=='__main__':
    verify('design_lock.json')
    assert not list(B.glob('*_test_run*'))
    files=[B/'design_lock.json',B/'predictions.jsonl']
    with files[1].open('x') as f:
        for m in MODELS:
            rows=list(predictions(m))
            print(m,collections.Counter(r['reason'] for r in rows),sum(r.get('consensus',0) for r in rows),flush=True)
            for r in rows:emit(f,r)
            files.extend(B/f'{m}_early_run01'/name for name in ('settings.json','records.jsonl','probes.jsonl','finished.json'))
    put(B/'prediction_lock.json',lock(files))
