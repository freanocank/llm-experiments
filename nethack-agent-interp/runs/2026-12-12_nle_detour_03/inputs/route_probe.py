"""Exploratory teacher-forced observations after the 0/8 finding. No new episodes.
On each shortest path already verified in NLE, compare before-turn scores on
exactly the same state and floor. The reference then advances, ignoring both.
"""
import datetime,json,sys,time
from collections import Counter
import numpy as np
from policy import O,I,lines,Harness,choose,write
from long import key,obs
from maps import question,path,go,point,D
from lock import R,sha,check
from repair import Controller,digest,fit,read,offsets,add
from localize import bits
def lock(create=False):
    files={'long-lock.json':check('long')}
    for p in (I/'route_probe.py',O/'long.jsonl',O/'templates.npz',O/'repair.jsonl'):files[str(p.relative_to(R))]=sha(p)
    dest=R/'route-lock.json'
    if create:
        assert not (O/'route_probe.jsonl').exists()
        with dest.open('x') as f:json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=files),f,indent=2)
    assert files==json.loads(dest.read_bytes())['files']
def states():
    for r in lines(O/'long.jsonl'):
        if r['arm']!='oracle':continue
        ep=r['episode']
        assert ep['success']
        n=0
        for j,s in enumerate([ep['initial']]+ep['steps'][:-1]):
            if r['actions'][j]=='down':
                n=0
                continue
            g=obs(s)
            p=point(g,'@')
            dist=len(path(g))
            best=[d for d in D if len(path(g,go(g,p,d)))==dist-1]
            assert r['actions'][j] in best
            yield dict(id=r['task']['id']+'_%02d'%j,depth=s['depth'],step=n,source=s['hash'],grid=g,
                       legal=[d for d in D if go(g,p,d)!=p],optimal=best,dist=dist)
            n+=1
def run():
    t=time.monotonic()
    v={}
    with Controller() as model,Harness() as agent,(O/'route_probe.jsonl').open('x') as f:
        for n,s in enumerate(states(),1):
            r=model.decide(agent,question(s['grid']))
            v[s['id']]=bits(model.saved[24,'residual'])
            write(f,dict(**s,**r))
            if n%16==0:print(n,round(time.monotonic()-t,2),flush=True)
    with (O/'route_probe.npz').open('xb') as f:np.savez(f,**v)
def verify(create=False):
    rows=lines(O/'route_probe.jsonl')
    assert len(rows)==128
    f=fit()
    b=offsets()
    orig={key(r['grid']):(r['action'],s['action']) for r,s in zip(lines(O/'test.jsonl'),lines(O/'repair.jsonl'),strict=True)}
    with np.load(O/'route_probe.npz') as z:
        assert len(z)==128
        for r,s in zip(rows,states(),strict=True):
            assert all(r[k]==v for k,v in s.items())
            v=z[r['id']]
            a=read(f,v)[0]
            assert a==r['pred'] and digest(v)==r['sha256']
            shift=r['shifts'][a]
            assert shift['events']==[dict(layer=24,site='residual',before=digest(v),after=digest(add(v,b[a])))]
            assert r['raw']['messages'][1]['content']==question(r['grid'])
            assert r['raw']['action']==choose(r['raw']['logits'])
            assert r['agent']['actions']==[r['action']]==[choose(shift['logits'])]
            if not r['step']:assert orig[key(r['grid'])]==(r['raw']['action'],r['action'])
    subgroups={'start':lambda r:r['step']==0,'later':lambda r:r['step']>0,'all':lambda r:True,'adjacent':lambda r:r['dist']==1}
    result={}
    for name,pick in subgroups.items():
        q=[r for r in rows if pick(r)]
        out=dict(n=len(q),multiple=sum(len(r['optimal'])>1 for r in q))
        for arm in ('raw','steer'):
            actions=[r['raw']['action'] if arm=='raw' else r['action'] for r in q]
            out[arm]=dict(hit=sum(a in r['optimal'] for a,r in zip(actions,q)),
                blocked=sum(a not in r['legal'] for a,r in zip(actions,q)))
        result[name]=out
    p=O/'route_probe_summary.json'
    if create:
        with p.open('x') as f:json.dump(result,f,indent=2)
    assert json.loads(p.read_bytes())==result
    print('PASS matched trajectory',result)
if __name__=='__main__':
    assert sys.argv[1:] in (['freeze'],['run'],['verify'])
    lock(sys.argv[1]=='freeze')
    if sys.argv[1]=='run':run()
    if sys.argv[1]!='freeze':verify(sys.argv[1]=='run')
