"""Exploratory ablations on the old 128 detours. Old evidence is never modified."""
from transfer import sha,freeze,PREV,O,I,fit,changes,unpack,Replay,bits,fingerprint,choose,lines,write
from metrics04 import margin
import sys,json,datetime,time
import numpy as np
def lock(new=False):
    freeze()
    files={str(p.relative_to(I.parents[1])):sha(p) for p in [I/'retest04.py',I.parent/'transfer-lock.json',PREV/'repair.jsonl',O/'statistics.json']}
    dest=I.parent/'retest-lock.json'
    if new:
        assert not (O/'retest.jsonl').exists()
        with dest.open('x') as f:json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=files,
            reason='After OOD results, repeat exactly the eight L24 interventions on the previous held-out detours. No new training. Descriptive.'),f,indent=2)
    assert json.loads(dest.read_bytes())['files']==files
def tasks():
    rows=sorted((r for r in lines(PREV/'test.jsonl') if r['condition']=='detour'),key=lambda q:q['id'])
    assert len(rows)==128
    return rows
def run():
    import mlx.core as mx
    start=time.monotonic()
    fitted=fit()
    with Replay() as model,(O/'retest.jsonl').open('x') as f:
        for j,r in enumerate(tasks(),1):
            state,values=model.base(r)
            h=bits(values[24,'residual'])
            assert fingerprint(h)==r['captures'][r['id']+'_L24']
            pred,variants=changes(fitted,h,r['id'])
            result={}
            for k,a in variants.items():
                z=mx.array(a).view(mx.bfloat16).reshape(1,1,-1)
                result[k]=model.run(state,{(24,'residual'):z},[(24,'residual')])
            write(f,dict(id=r['id'],pred=pred,patch=result))
            if j%8==0:print('retest',j,round(time.monotonic()-start,1),flush=True)
def verify(create=False):
    fitdata=fit()
    rows=tasks()
    old={r['id']:r for r in lines(PREV/'repair.jsonl')}
    with np.load(PREV/'states.npz') as data:
        for r,z in zip(rows,lines(O/'retest.jsonl'),strict=True):
            i=r['id']
            assert i==z['id']
            h=data[i+'_L24']
            pred,variants=changes(fitdata,h,i)
            assert z['pred']==pred==old[i]['pred']
            assert z['patch']['steer']==old[i]['shifts'][pred]
            assert z['patch']['identity']['logits']==r['logits']
            assert set(z['patch'])==set(variants)
            for k,b in variants.items():
                x=z['patch'][k]
                assert choose(x['logits'])==x['action']
                assert x['events']==[dict(layer=24,site='residual',before=fingerprint(h),after=fingerprint(b))]
            r.update(z)
    def tied(x):return list(x['logits'].values()).count(max(x['logits'].values()))>1
    out={}
    for k in variants:
        clean=[r for r in rows if not tied(r) and not tied(r['patch'][k])]
        count=lambda q:sum(r['patch'][k]['action']!=r['action'] for r in q)
        out[k]=dict(changed=count(rows),correct=sum(r['patch'][k]['action']==r['optimal'] for r in rows),clean=len(clean),
                    clean_changed=count(clean),reduction=float(np.mean([margin(r)-margin(r,k) for r in rows])))
    delta=np.array([sum(margin(r,'random%d'%i) for i in range(4))/4-margin(r,'erase') for r in rows]).reshape(32,4).mean(1)
    rng=np.random.Generator(np.random.PCG64(121204))
    samples=np.hstack([rng.choice(np.arange(j,32,2),size=(20000,16)) for j in range(2)])
    out['matched']=dict(mean=float(delta.mean()),by_family=delta.tolist(),ci=np.quantile(delta[samples].mean(1),[.025,.975]).tolist())
    dest=O/'retest_summary.json'
    if create:
        with dest.open('x') as f:json.dump(out,f,indent=2)
    assert out==json.loads(dest.read_bytes())
    print('PASS old maps',out['erase'],out['matched']['mean'],out['matched']['ci'])
if __name__=='__main__':
    mode=sys.argv[1]
    assert mode in ['freeze','run','verify']
    lock(mode=='freeze')
    if mode=='run':run()
    if mode!='freeze':verify(mode=='run')
