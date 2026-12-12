"""Follow-up on unseen order conditions, after examining the first twelve placement pairs."""
import sys,random
from statistics import mean
from datetime import datetime,timezone
from context import I,O,sha,Local,Harness,renderer,main_axis,fixtures,validate,diff,write,load,save,lines,DATA,LOCK
import placement, meaning
RAW=O/'order_calls.jsonl'
L=O/'order_lock.json'
A=O/'order.json'
ARMS=('base','edit','same')
def forms(t):
    qs=meaning.prompts(t)
    def flip(s):
        x=s.index('，向')
        y=s.index('。',x)
        a,b=s[x+1:y].split('，')
        return s[:x+1]+b+'，'+a+s[y:]
    v={k:flip(qs[k]) for k in ARMS}
    q=placement.questions(t,'111','early_yx')
    assert all(v[k]==q[k] for k in q)
    return v
def design():
    rng=random.Random(12120788)
    for i,t in enumerate(fixtures()):
        yield t,rng.sample(ARMS,3) if i>=12 else ['same']
def check(mode):
    h={p.name:sha(p) for p in [I/'order.py',I/'order_plan.md',I/'meaning.py',I/'placement.py',LOCK,placement.REPORT,meaning.R]}
    if mode=='freeze':
        assert not RAW.exists() and not A.exists()
        render=renderer()
        for t,_ in design():
            ids=[render(v)[1] for v in forms(t).values()]
            pos=319 if main_axis(t) else 314
            assert len(ids[0])==623 and diff(ids[0],ids[1])[0]==pos and diff(ids[1],ids[2])[0]==pos+3
        save(L,dict(utc=datetime.now(timezone.utc).isoformat(),h=h))
    assert load(L)['h']==h
def collect():
    with Harness() as agent,RAW.open('x') as out:
        model=Local()
        for t,order in design():
            qs=forms(t)
            z={k:agent.proposal(qs[k],model) for k in order}
            write(out,dict(id=t['id'],order=order,**z))
            print(t['id'],flush=True)
def merge(render):
    x={r['id']:r for r in lines(DATA) if r['mask']=='111' and r['style']=='fixed'}
    same={r['id']:r['same'] for r in lines(meaning.R)}
    y={r['id']:r for r in lines(placement.RAW) if r['mask']=='111' and r['condition']=='early_yx'}
    assert len(x)==len(same)==48 and len(y)==12
    for (t,order),r in zip(design(),lines(RAW),strict=True):
        a=t['id']
        assert r['id']==a and r['order']==order and set(r)==set(order)|{'id','order'}
        first={**x[a],'same':same[a]}
        second={**y.get(a,{}),**r}
        for k,q in forms(t).items():
            z=second[k];validate(q,z)
            if render:assert render(q)==(z['rendered'],z['input_ids'])
        d='west' if main_axis(t) else 'north'
        for which in ('edit','same'):
            row=dict(id=a,axis=t['axis'],distance=t['distance'],arm=which,first=a in y)
            for name,v in [('xy',first),('yx',second)]:
                b,e=v['base'],v[which]
                row[name]=dict(base=b['action'],edit=e['action'],word=e['action']==d,changed=b['action']!=e['action'],
                  feasible0=b['action']==t['axis'],feasible1=e['action']==t['axis'],
                  tie=meaning.tie(b) or meaning.tie(e),D=meaning.gap(e,d)-meaning.gap(b,d))
            yield row
def group(sub):
    def brief(q):
        r={'n':len(q)}
        if not q:return r
        r['both_change']=sum(t['xy']['changed'] and t['yx']['changed'] for t in q)
        r['decrease']=sum(t['xy']['D']>t['yx']['D'] for t in q)
        r['delta']=mean(t['yx']['D']-t['xy']['D'] for t in q)
        for k in ('xy','yx'):
            r[k]=dict(D=mean(t[k]['D'] for t in q),**{v:sum(t[k][v] for t in q) for v in ('changed','word','feasible0','feasible1','tie')})
        return r
    return dict(all=brief(sub),untied=brief([z for z in sub if not(z['xy']['tie'] or z['yx']['tie'])]),
         strata={a+str(n):brief([r for r in sub if r['distance']==n and r['axis']==a]) for a in sorted({r['axis'] for r in sub}) for n in (2,3,4)})
def summarize(render):
    rows=list(merge(render));assert len(rows)==96
    groups={}
    for k in ('NS','EW'):
        for p in (True,False):
            for arm in ('edit','same'):
                q=[r for r in rows if r['axis'][0].upper() in k and r['first']==p and r['arm']==arm]
                groups['_'.join([k,'discovery' if p else 'followup',arm])]=group(q)
    return dict(hashes={p.name:sha(p) for p in (L,DATA,RAW,placement.RAW,meaning.R)},groups=groups,per_pair=rows)
if __name__=='__main__':
    mode=sys.argv[1]
    assert __debug__ and mode in ('freeze','run','create','verify','tokens')
    check(mode)
    if mode=='run':collect()
    if mode in ('create','verify','tokens'):
        v=summarize(renderer() if mode=='tokens' else None)
        if mode=='create': save(A,v)
        assert load(A)==v
    print('PASS order',mode)
