"""Post-hoc controls after the low baseline in the two-target task.
Delete the unneeded axis clause, or replace it with an equally long true statement about the labels.
The target token position is required to match in the equal-length condition.
"""
import itertools,json,sys,random,time
from datetime import datetime,timezone
from collections import Counter
from contextlib import ExitStack
import contrast as c
K=c.O/'neutral_lock.json';F=c.O/'neutral_calls.jsonl';P=c.O/'neutral.json'
def variants(t,qs):
    clause='向东 x 增加。' if c.axis(t)=='NS' else '向南 y 增加。'
    return {x+'_'+name:qs[x+'_base'].replace(clause,replace) for x in 'AB' for name,replace in [('drop',''),('equal','地点用字母标记。')]}
def jobs():
    rng=random.Random(12120883)
    for t,qs,_ in c.design():
        v=variants(t,qs)
        yield t,v,rng.sample(list(v),4)
def work(mode):
    files={p.name:c.sha(p) for p in (c.LOCK,c.RAW,c.SUMMARY,c.I/'contrast.py',c.I/'neutral.py')}
    if mode=='freeze':assert not K.exists() and not F.exists()
    else:assert c.load(K)['files']==files
    ref=c.load(c.LOCK)['data']['spec']
    saved=c.lines(F) if F.exists() else []
    assert 0<=len(saved)<=24 and (mode in ('run','freeze') or len(saved)==24)
    render=c.renderer() if mode in ('freeze','full') else None
    seen=set();hashes=[]
    with ExitStack() as ctx:
        if mode=='run' and len(saved)<24:
            agent=ctx.enter_context(c.Harness());model=c.Local()
            out=ctx.enter_context(F.open('a'))
        for j,(t,v,sequence) in enumerate(jobs()):
            row=dict(id=t['id'],sequence=sequence);ids={}
            for k in sequence:
                q=v[k];seen.add(q)
                if mode=='freeze':s,x=render(q)
                else:
                    z=saved[j][k] if j<len(saved) else agent.proposal(q,model)
                    c.validate(q,z)
                    s,x=z['rendered'],z['input_ids']
                    if render:assert render(q)==(s,x)
                    row[k]=z
                ids[k]=x;hashes.append(c.key([q,s,x]))
            assert c.diff(ids['A_equal'],ids['B_equal'])[0]==ref[t['id']][1] and len(ids['A_equal'])==481
            assert c.diff(ids['A_drop'],ids['B_drop'])[0]==317 and len(ids['A_drop'])==476
            if j<len(saved):assert saved[j]==row
            elif mode=='run':c.write(out,row);print(j,flush=True)
    assert len(seen)==96
    if mode=='freeze':c.save(K,dict(files=files,utc=datetime.now(timezone.utc).isoformat(),digest=c.key(hashes),
                       purpose='Exploratory after seeing mirrored scores. Token-matched label statement and deletion.'))
    assert c.load(K)['digest']==c.key(hashes)
def compute():
    items=[]
    for (t,_,_),r,z in zip(jobs(),c.lines(c.RAW),c.lines(F),strict=True):
        assert t['id']==r['id']==z['id']
        items.append((t,dict(r,**z)))
    out=dict(files={p.name:c.sha(p) for p in (K,F)})
    for subset in ('all','NS','EW'):
        group=out[subset]={}
        for condition in ('base','edit','same','equal','drop'):
            values=[]
            for t,v in items:
                if subset!='all' and c.axis(t)!=subset:continue
                u,w=(v[x+'_'+condition] for x in 'AB')
                a,b=[z['action'] for z in (u,w)]
                right=[z['action']==t['targets'][x]['axis'] for x,z in zip('AB',[u,w])]
                before=[v[x+'_base']['action']==t['targets'][x]['axis'] for x in 'AB']
                values.append(dict(id=t['id'],correct=sum(right),both=all(right),changed=a!=b,
                  lost=sum(g and not h for g,h in zip(before,right)),gain=sum(h and not g for g,h in zip(before,right)),
                  ties=sum(c.tie(z) for z in (u,w)),actions=[a,b]))
            group[condition]=dict(n=len(values),rows=values,**{k:sum(x[k] for x in values) for k in ('correct','both','changed','lost','gain','ties')})
    return out
if __name__=='__main__':
    mode=sys.argv[1];assert __debug__ and mode in ('freeze','run','create','verify','full')
    work(mode)
    if mode in ('create','verify','full'):
        result=compute()
        if mode=='create':c.save(P,result)
        assert c.load(P)==result
        for k,v in result['all'].items():print(k,{a:b for a,b in v.items() if a!='rows'})
    print('PASS neutral',mode)
