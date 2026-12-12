"""Follow-up after seeing partial data. Cross the named direction with the sign verb.
Full fields in 48 selected states. Keep both canonical increases from the main experiment.
"""
import random,itertools,sys,json
from datetime import datetime,timezone
from collections import Counter
from statistics import mean
from context import I,O,LOCK,DATA,fixtures,main_axis,pair,diff,validate,renderer,freeze,sha,load,save,lines,write,Local,Harness
K=O/'meaning_lock.json'
R=O/'meaning_calls.jsonl'
P=O/'meaning.json'
def prompts(t):
    axis='x' if main_axis(t) else 'y'
    b,e=pair(t,'fixed','111').values()
    out=dict(base=b,edit=e,reverse=b.replace(axis+' 增加',axis+' 减少'),same=e.replace(axis+' 增加',axis+' 减少'))
    assert len(set(out.values()))==4
    return out
def changes(t,x):
    a=314 if main_axis(t) else 319
    for u,v,j in [('base','edit',a),('reverse','same',a),('base','reverse',a+3),('edit','same',a+3)]:
        assert len(x[u])==623 and diff(x[u],x[v])[0]==j
def check(mode):
    freeze('verify')
    h={p.name:sha(p) for p in (I/'meaning.py',LOCK)}
    if mode=='freeze':
        assert not R.exists() and not P.exists()
        render=renderer()
        for t in fixtures():changes(t,{k:render(q)[1] for k,q in prompts(t).items()})
        save(K,dict(utc=datetime.now(timezone.utc).isoformat(),files=h,exposure='Partial primary responses had been seen before proposing this exploratory control.'))
    assert load(K)['files']==h
def design():
    rng=random.Random(122711)
    tasks=fixtures()
    rng.shuffle(tasks)
    for t in tasks:yield t,rng.sample(['same','reverse'],2)
def collect():
    with Harness() as agent,R.open('x') as out:
        model=Local()
        for t,order in design():
            qs=prompts(t)
            x={v:agent.proposal(qs[v],model) for v in order}
            write(out,dict(id=t['id'],order=order,**x))
            print(t['id'],flush=True)
def tie(z):
    vals=list(z['logits'].values())
    return vals.count(max(vals))>1
def gap(z,d):
    return z['logits'][d]-max(y for a,y in z['logits'].items() if a!=d)
def analysis():
    source={r['id']:r for r in lines(DATA) if r['mask']=='111' and r['style']=='fixed'}
    assert len(source)==48
    v={'NS':[],'EW':[]}
    for (t,order),r in zip(design(),lines(R),strict=True):
        assert r['id']==t['id'] and r['order']==order
        z={**source[t['id']],**r}
        qs=prompts(t)
        for k,q in qs.items():validate(q,z[k])
        changes(t,{k:z[k]['input_ids'] for k in qs})
        v['NS' if main_axis(t) else 'EW'].append((t,z))
    result={'files':{p.name:sha(p) for p in (R,K,DATA)}}
    for tag,items in v.items():
        d='west' if tag=='NS' else 'north'
        ans=result[tag]=dict(n=len(items),arms={},pairs={})
        for k in qs:
            ans['arms'][k]=dict(actions=dict(Counter(z[k]['action'] for t,z in items)),word=sum(z[k]['action']==d for t,z in items),
              feasible=sum(z[k]['action']==t['axis'] for t,z in items),margin=mean(gap(z[k],d) for t,z in items),ties=sum(tie(z[k]) for t,z in items))
        for a,b in itertools.combinations(qs,2):
            u=[(t,z) for t,z in items if not(tie(z[a]) or tie(z[b]))]
            ans['pairs'][a+'_'+b]=dict(change=sum(z[a]['action']!=z[b]['action'] for t,z in items),
                lost=sum(z[a]['action']==t['axis']!=z[b]['action'] for t,z in items),
                gained=sum(z[a]['action']!=t['axis']==z[b]['action'] for t,z in items),
                n_untied=len(u),change_untied=sum(z[a]['action']!=z[b]['action'] for t,z in u),
                delta=mean(gap(z[b],d)-gap(z[a],d) for t,z in items))
    return result
if __name__=='__main__':
    mode=sys.argv[1]
    assert __debug__ and mode in ('freeze','run','create','verify')
    check(mode)
    if mode=='run':collect()
    if mode in ('create','verify'):
        out=analysis()
        if mode=='create':save(P,out)
        assert load(P)==out
    print('PASS meaning',mode)
