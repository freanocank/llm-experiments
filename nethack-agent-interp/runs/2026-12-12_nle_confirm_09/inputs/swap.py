"""Post hoc within-layout label reversal. Separate receipts and local freeze."""
from confirm import O,I,MAP,LOCK,load,save,sha,check,renderer,lines,prompts,diff,validate,key,Harness,Local,write,OPPOSITE,ExitStack,random,datetime,timezone,sys
from statistics import mean
F=O/'swap.jsonl'
K=O/'swap_lock.json'
def collect(mode):
    check()
    lock={p.name:sha(p) for p in [I/'swap.py',I/'swap_plan.md',LOCK,MAP,O/'calls.jsonl',O/'directional.json',O/'results.json']}
    if mode=='freeze':assert not K.exists() and not F.exists()
    else:assert load(K)['files']==lock
    render=renderer() if mode in ('freeze','full') else None
    old=lines(F) if F.exists() else []
    assert len(old)<=24 and (len(old)==24 or mode in ('freeze','run'))
    rng=random.Random(12120917);digests={};changed={};seen=set()
    with ExitStack() as st:
        if mode=='run' and len(old)<24:
            h=st.enter_context(Harness());model=Local();out=st.enter_context(F.open('a'))
        for j,(t,c) in enumerate(zip(load(MAP)['fixtures'],lines(O/'calls.jsonl'),strict=True)):
            tid=t['id'];assert tid==c['id']
            a=prompts(t);b=prompts(dict(t,targets=dict(A=t['targets']['B'],B=t['targets']['A'])))
            qs={s+x:d[x+'_base'] for s,d in [('o',a),('s',b)] for x in 'AB'}
            order=list(qs);rng.shuffle(order);r=dict(id=tid,sequence=order);ids={}
            for k in order:
                q=qs[k];seen.add(q)
                if mode=='freeze':s,x=render(q)
                else:
                    z=old[j][k] if j<len(old) else h.proposal(q,model)
                    validate(q,z);s,x=z['rendered'],z['input_ids'];r[k]=z
                    if render:assert render(q)==(s,x)
                ids[k]=x;name=tid+k;digests[name]=key([q,s,x]);assert len(x)==481
                if mode!='freeze':assert digests[name]==load(K)['hashes'][name]
            for x in 'AB':
                assert ids['o'+x]==c[x+'_base']['input_ids']
                edits=[(n,u,v) for n,(u,v) in enumerate(zip(ids['o'+x],ids['s'+x],strict=True),1) if u!=v]
                assert len(edits)==2 and {tuple(e[1:]) for e in edits}=={(357,417),(417,357)}
                changed[tid+x]=[e[0] for e in edits]
            assert diff(ids['oA'],ids['oB'])==diff(ids['sA'],ids['sB'])
            if j<len(old):assert old[j]==r
            elif mode=='run':write(out,r);print(tid,flush=True)
    assert len(seen)==96
    data=dict(files=lock,hashes=digests,map_positions=changed)
    if mode=='freeze':save(K,dict(**data,utc=datetime.now(timezone.utc).isoformat()))
    x=load(K);x.pop('utc');assert x==data
    print('PASS additional label swap',mode,len(seen))
def compute():
    rows=[]
    for t,c,r in zip(load(MAP)['fixtures'],lines(O/'calls.jsonl'),lines(F),strict=True):
        d=t['axis'];e=OPPOSITE[d];m={k:r[k]['logits'][d]-r[k]['logits'][e] for k in r['sequence']}
        u=m['oA']-m['oB'];v=m['sA']-m['sB']
        goals=dict(oA=d,oB=e,sA=e,sB=d)
        rows.append(dict(id=t['id'],axis=d,order=t['first'],m=m,u=u,v=v,interaction=(u-v)/2,bias=(u+v)/2,
          correct=sum(r[k]['action']==a for k,a in goals.items()),strict=sum(m[k]*(1 if a==d else -1)>0 for k,a in goals.items()),
          score_repeat=sum(c[x+'_base']['logits']==r['o'+x]['logits'] for x in 'AB'),
          action_repeat=sum(c[x+'_base']['action']==r['o'+x]['action'] for x in 'AB')))
    assert len(rows)==24
    def summary(q):
        v=[r['interaction'] for r in q]
        return dict(n=len(q),positive=sum(x>0 for x in v),negative=sum(x<0 for x in v),zero=v.count(0),mean=mean(v),
            abs_bias=mean(abs(r['bias']) for r in q),both=sum(r['u']>0 and r['v']<0 for r in q),all4=sum(r['strict']==4 for r in q),
            **{k:sum(r[k] for r in q) for k in ('correct','strict','score_repeat','action_repeat')})
    return dict(summary=summary(rows),groups={x:summary([r for r in rows if r['axis']==x]) for x in OPPOSITE},rooms=rows)
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('freeze','run','verify','full')
    mode=sys.argv[1];collect(mode)
    if mode!='freeze':
        d=compute();p=O/'swap.json'
        if mode=='run' and not p.exists():save(p,d)
        assert d==load(p);print(d['summary'])
