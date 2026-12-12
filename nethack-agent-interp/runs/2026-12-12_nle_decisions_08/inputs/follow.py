"""New-seed single confirmation of a secondary result. Do not pool with the primary tests."""
import math,sys,random,itertools
from contextlib import ExitStack
from datetime import datetime,timezone
from collections import Counter
import study as c
from wild_design import load,save,sha,OPPOSITE
K=c.O/'follow_lock.json';M=c.O/'follow_seeds.json';F=c.O/'follow_calls.jsonl';P=c.O/'follow.json'
def tests():
    rng=random.Random(9030000)
    ts=load(M)['fixtures']
    assert Counter((t['axis'],t['distance']) for t in ts)=={(a,k):4 for a in ['north','south'] for k in [2,3,4]}
    for t in ts:
        for o in rng.sample(['xy','yx'],2):
            yield t,o,rng.sample(['base','same'],2)
def stage(mode):
    c.lock('verify')
    hashes={p.name:sha(p) for p in [M,c.O/'follow_map_lock.json',c.I/'follow.py',c.I/'follow_plan.md',c.I/'study.py',c.O/'primary.json']}
    if mode=='freeze':assert not F.exists()
    else:assert load(K)['files']==hashes
    render=c.renderer() if mode in ('freeze','full') else None
    done=c.lines(F) if F.exists() else []
    assert len(done)<=48 and (mode in ('run','freeze') or len(done)==48)
    seen=set();evidence=[]
    with ExitStack() as ctx:
        if mode=='run' and len(done)<48:
            agent=ctx.enter_context(c.Harness());model=c.Local()
            out=ctx.enter_context(F.open('a'))
        for j,(t,o,seq) in enumerate(tests()):
            x=dict(id=t['id'],order=o,sequence=seq)
            ids={}
            for a in seq:
                q=c.prompt(t,'route',o,a);seen.add(q)
                if mode=='freeze':s,v=render(q)
                else:
                    z=done[j][a] if j<len(done) else agent.proposal(q,model)
                    c.validate(q,z)
                    s,v=z['rendered'],z['input_ids']
                    if render:assert (s,v)==render(q)
                    x[a]=z
                ids[a]=v;evidence.append(c.key((q,s,v)))
            idx=314 if o=='xy' else 319
            assert len(ids['base'])==601 and [i for i,(a,b) in enumerate(zip(ids['base'],ids['same'],strict=True),1) if a!=b]==[idx,idx+3]
            if j<len(done):assert done[j]==x
            elif mode=='run':
                c.write(out,x)
                if j%2:print(j+1,flush=True)
    assert len(seen)==96
    digest=c.key(evidence)
    if mode=='freeze':save(K,dict(files=hashes,digest=digest,utc=datetime.now(timezone.utc).isoformat()))
    assert load(K)['digest']==digest
def compute():
    from score import details,primary,SEED
    import numpy as np
    ts=load(M)['fixtures']
    ix={(r['id'],r['order'],'route'):r for r in c.lines(F)}
    assert len(ix)==48
    out=dict(files={p.name:sha(p) for p in (M,K,F,c.I/'score.py')})
    for order in ('xy','yx'):
        a=('route',order,'base');b=('route',order,'same')
        result=details(ts,ix,a,b)
        if order=='xy':out['test']=primary(result,np.random.default_rng(SEED))
        result['by_axis']={k:details([t for t in ts if t['axis']==k],ix,a,b)['all'] for k in ('north','south')}
        out[order]=result
    return out
if __name__=='__main__':
    mode=sys.argv[1]
    assert __debug__ and mode in ('freeze','run','create','verify','full')
    stage(mode)
    if mode in ('create','verify'):
        v=compute()
        if mode=='create':save(P,v)
        assert load(P)==v
        print('PASS test',v['test'])
    print('PASS follow',mode)
