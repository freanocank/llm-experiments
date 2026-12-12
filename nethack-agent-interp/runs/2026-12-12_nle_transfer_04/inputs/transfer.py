"""Frozen detour readout, selective subspace ablation and matched rotation controls."""
from pathlib import Path
import sys,datetime,hashlib,json,time,random
import numpy as np
from policy import O,I,Harness,lines,write,DIR,choose
from maps import question
from layouts import PREV
from localize import Replay,bits,fingerprint,FULL
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def freeze(new=False):
    paths=[I/f for f in 'transfer_plan.md transfer.py layouts.py maps.py policy.py dsh.mjs config.json localize.py verify_localize.py engine.py replica04.py'.split()]
    paths.extend([PREV/f for f in 'dev.jsonl dev_states.npz templates.npz cases.jsonl gates.jsonl test.jsonl states.npz replicate_1p5b_vectors.npz replicate_7b_vectors.npz'.split()])
    paths.append(O/'layouts.jsonl')
    rec={str(p.relative_to(I.parents[1])):sha(p) for p in paths}
    dest=I.parent/'transfer-lock.json'
    if new:
        assert not (O/'transfer.jsonl').exists()
        with dest.open('x') as fp:json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=rec),fp,indent=2)
    assert json.loads(dest.read_bytes())['files']==rec
def unpack(v):return (v.astype('<u4')<<16).view('<f4').astype(np.float64)
def add(h,b):
    u=(unpack(h).astype('<f4')+b.astype('<f4')).view('<u4')
    return ((u+0x7fff+((u>>16)&1))>>16).astype('<u2')
def ridge(x,y):
    mu=x.mean(0)
    u=x-mu
    gram=u@u.T
    lam=np.trace(gram)/len(x)
    coeff=u.T@np.linalg.solve(gram+lam*np.eye(len(u)),y-y.mean(0))
    return mu,coeff,y.mean(0)
def scores(model,x):
    mu,w,prior=model
    return (x-mu)@w+prior
def fit():
    rows=sorted((r for r in lines(PREV/'dev.jsonl') if r['condition']=='detour'),key=lambda r:r['id'])
    with np.load(PREV/'dev_states.npz') as v:x=np.stack([unpack(v[r['id']+'_L24']) for r in rows])
    y=np.eye(4)[[list(DIR).index(r['optimal']) for r in rows]]
    model=ridge(x,y)
    basis,s,_=np.linalg.svd(model[1],full_matrices=False)
    assert s[2]>1e-8 and s[3]<1e-8
    with np.load(PREV/'templates.npz') as v:t=np.stack([unpack(v[d]) for d in DIR])
    return model,basis[:,:3],dict(zip(DIR,t-t.mean(0)))
def changes(fitted,h,name):
    model,basis,templates=fitted
    x=unpack(h)
    pred=choose(dict(zip(DIR,scores(model,x))))
    component=((x-model[0])@basis)@basis.T
    amp=np.linalg.norm(component)
    delta=dict(identity=np.zeros_like(x),erase=-component,invert=-2*component,steer=templates[pred])
    seed=int(hashlib.sha256(('121204'+name).encode()).hexdigest()[:16],16)
    rng=np.random.Generator(np.random.PCG64(seed))
    for j in range(4):
        v=rng.normal(size=len(x))
        v-=(v@basis)@basis.T
        delta['random%d'%j]=v*(amp/np.linalg.norm(v))
    return pred,{k:add(h,b) for k,b in delta.items()}
def run():
    import mlx.core as mx
    freeze()
    tasks=lines(O/'layouts.jsonl')
    random.Random(121204).shuffle(tasks)
    fitted=fit()
    vectors={}
    start=time.monotonic()
    with (O/'transfer.jsonl').open('x') as f,Harness() as agent,Replay() as model:
        for n,r in enumerate(tasks,1):
            model.mode='base'
            model.state={}
            model.saved={}
            model.pos=-1
            raw=agent.proposal(question(r['grid']),model.local)
            assert model.pos==16 and len(model.state)==32 and len(raw['input_ids'])==462
            vec={str(l):bits(model.saved[l,'residual']) for l in FULL}
            h=vec['24']
            name=r['id']
            vectors.update({name+'_L'+l:v for l,v in vec.items()})
            pred,changed=changes(fitted,h,name)
            out={}
            for k,a in changed.items():
                v=mx.array(a).view(mx.bfloat16).reshape(1,1,-1)
                out[k]=model.run(model.state,{(24,'residual'):v},[(24,'residual')])
                assert out[k]['events'][0]['after']==fingerprint(a)
            assert all(out['identity'][k]==raw[k] for k in ['action','top_id','logits'])
            # Submit the actual recomputed steered action through a fresh dsh request.
            def altered(messages,tools,free=False):
                assert not free and messages==raw['messages'] and tools==raw['tools']
                return out['steer']
            proof=agent.proposal(question(r['grid']),altered)['agent']
            write(f,dict(**r,**raw,pred=pred,patch=out,steered_agent=proof,
                    captures={l:fingerprint(v) for l,v in vec.items()}))
            if n%8==0:print('transfer',n,round(time.monotonic()-start,2),flush=True)
    with (O/'transfer.npz').open('xb') as f:np.savez(f,**vectors)
if __name__=='__main__':
    assert sys.argv[1:] in (['freeze'],['run'])
    if sys.argv[1]=='freeze':freeze(True)
    else:run()
