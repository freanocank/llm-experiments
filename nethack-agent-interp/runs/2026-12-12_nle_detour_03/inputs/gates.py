"""Supplement, preserving goal direction and the first optimal step, flipping the far gates."""
import sys,time,json,datetime,hashlib
from policy import lines,write,O,I,DIR,Harness,choose
from lock import R,check,sha
from maps import path,point,D,OP,question,go
from repair import Controller,fit,read,add,offsets,digest
import numpy as np
def lock(new=False):
    files={'repair-lock.json':check('repair')}
    for p in (I/'gates.py',I/'gates.md',O/'templates.npz',O/'test.jsonl',O/'states.npz'):
        files[str(p.relative_to(R))]=sha(p)
    dest=R/'gates-lock.json'
    if new:
        assert not (O/'gates.jsonl').exists()
        with dest.open('x') as f:json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=files),f,indent=2)
    assert files==json.loads(dest.read_bytes())['files']
def items(name='test'):
    return {r['id']:r for r in lines(O/f'{name}.jsonl') if r['condition']=='detour'}
def task(r,rows):
    g=r['grid']
    a=r['optimal']
    other=rows[r['family']+'_'+r['goal']+'_'+OP[a]]['grid']
    dx,dy=D[r['goal']]
    new=[''.join(other[y][x] if (x-4)*dx+(y-4)*dy<0 else v for x,v in enumerate(line)) for y,line in enumerate(g)]
    assert sum(a!=b for a,b in zip(''.join(new),''.join(g)))==2
    assert path(new)==r['route']
    assert [d for d in D if 1+len(path(new,go(new,(4,4),d)))==len(r['route'])]==[a]
    return new
def run():
    data=items()
    grids={i:task(r,data) for i,r in data.items()}
    states={}
    t=time.monotonic()
    with Controller() as model,Harness() as agent,(O/'gates.jsonl').open('x') as log:
        from localize import bits
        for n,(i,g) in enumerate(grids.items(),1):
            rec=model.decide(agent,question(g))
            states[i]=bits(model.saved[24,'residual'])
            assert digest(states[i])==rec['sha256']
            write(log,dict(id=i,grid=g,**rec))
            if n%16==0:print('gates',n,round(time.monotonic()-t,2),flush=True)
    with (O/'gates.npz').open('xb') as f:np.savez(f,**states)
def features(r,kind):
    if kind=='cells':return np.eye(4)[['.@#G'.index(t) for t in ''.join(r['grid'])]].ravel()
    return np.array([r['logits'][d] for d in DIR])
def baseline(data,kind):
    train=items('dev')
    x=np.stack([features(r,kind) for r in train.values()])
    m=x.mean(0)
    u=x-m
    y=np.eye(4)[[list(DIR).index(r['optimal']) for r in train.values()]]
    g=u@u.T
    w=u.T@np.linalg.solve(g+np.trace(g)/64*np.eye(64),y-y.mean(0))
    def pick(r):
        s=(features(r,kind)-m)@w+.25
        return next(d for d,v in zip(DIR,s) if v>=s.max()-1e-10)
    return {i:pick(r) for i,r in data.items()}
def verify(create):
    data=items()
    shifts={r['id']:r for r in lines(O/'repair.jsonl')}
    extra={r['id']:r for r in lines(O/'gates.jsonl')}
    assert set(data)==set(extra) and len(data)==128
    new={}
    delta=offsets()
    trained=fit()
    with np.load(O/'gates.npz') as states:
        assert len(states)==128
        for i,r in data.items():
            x=extra[i]
            z=x['raw']
            assert x['grid']==task(r,data) and z['messages'][1]['content']==question(x['grid'])
            assert sum(a!=b for a,b in zip(z['input_ids'],r['input_ids'],strict=True))==2
            assert choose(z['logits'])==z['action']
            h=states[i]
            pred,scores=read(trained,h)
            assert pred==x['pred'] and max(abs(scores[d]-x['scores'][d]) for d in DIR)<1e-8
            a=x['shifts'][pred]
            assert a['events']==[dict(layer=24,site='residual',before=digest(h),after=digest(add(h,delta[pred])))]
            assert x['agent']['actions']==[choose(a['logits'])]==[x['action']]
            new[i]=dict(r,grid=x['grid'],**z)
    def values(ds,extra):
        return dict(raw={i:r['action'] for i,r in ds.items()},probe={i:extra[i]['pred'] for i in ds},
                    steer={i:extra[i]['action'] for i in ds},cells=baseline(ds,'cells'),logits=baseline(ds,'logits'))
    old,fresh=values(data,shifts),values(new,extra)
    result={}
    for k in old:
        a,b=old[k],fresh[k]
        right=lambda i:data[i]['optimal']
        pair=lambda i:data[i]['family']+'_'+data[i]['goal']+'_'+OP[right(i)]
        result[k]=dict(n=len(a),original=sum(a[i]==right(i) for i in a),modified=sum(b[i]==right(i) for i in a),
            irrelevant_flip=sum(a[i]!=b[i] for i in a),relevant_flip=sum(a[i]!=b[pair(i)] for i in a),
            relevant_both=sum(a[i]==right(i) and b[pair(i)]==OP[right(i)] for i in a),
            irrelevant_both=sum(a[i]==right(i)==b[i] for i in a),old_pred=a,new_pred=b)
    path=O/'gates_summary.json'
    if create:
        with path.open('x') as f:json.dump(result,f,indent=2)
    assert json.loads(path.read_bytes())==result
    for k,z in result.items():print('PASS',k,[v for v in z.values() if type(v)==int])
if __name__=='__main__':
    assert sys.argv[1:] in (['freeze'],['run'],['verify'],['summary'])
    lock(sys.argv[1]=='freeze')
    if sys.argv[1]=='run':run()
    if sys.argv[1] in ('verify','summary'):verify(sys.argv[1]=='summary')
