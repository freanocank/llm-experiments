"""Post-acquisition indexing correction. The locked follow.py's compute() keyed
records by (id, order, style), whereas score.details looks up (id, style, order).
Keep that file and all 96 responses intact. No change to the specified tests.
"""
from follow import stage,load,save,sha,c,M,K,F,P,sys
from score import details,primary,SEED
import numpy as np
def compute():
    ts=load(M)['fixtures']
    ix={(r['id'],'route',r['order']):r for r in c.lines(F)}
    assert len(ix)==48
    out=dict(files={p.name:sha(p) for p in (M,K,F,c.I/'score.py',c.I/'follow_score.py')})
    for order in ('xy','yx'):
        a=('route',order,'base');b=('route',order,'same')
        result=details(ts,ix,a,b)
        if order=='xy':out['test']=primary(result,np.random.default_rng(SEED))
        result['by_axis']={k:details([t for t in ts if t['axis']==k],ix,a,b)['all'] for k in ('north','south')}
        out[order]=result
    return out
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('create','verify')
    stage('verify')
    v=compute()
    if sys.argv[1]=='create':save(P,v)
    assert load(P)==v
    print('PASS follow-up scoring',v['test'])
