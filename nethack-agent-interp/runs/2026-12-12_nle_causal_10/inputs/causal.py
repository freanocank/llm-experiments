"""Offline matched controls and activation additions with exact replay at the final prefix token."""
from design import (I,O,load,save,np,sha,key,lock,validate,REQ,DELTA,SITES,tag,prior,LOCK,lines,write,choose,Harness,datetime,timezone,sys,f64)
from localize import Replay,bits,fingerprint
K=O/'causal_lock.json';F=O/'interventions.jsonl';V=O/'base_vectors.npz'
def offsets(d,cue):
    a=d[cue+'_r24'];b=d[('south' if cue=='east' else 'east')+'_r24']
    h=d[cue+'_h12'];j=d[cue+'_h16']
    return {'identity':('r24',None),'r24':('r24',a),'shuffle':('r24',np.random.default_rng(121210).permutation(a)),
            'reverse':('r24',-a),'pooled':('r24',(a+b)*.5),'other':('r24',b),'h12':('h12',h),
            'h16':('h16',j),'match16':('h16',j*(np.linalg.norm(h)/np.linalg.norm(j)))}
def round16(v):
    assert np.isfinite(v).all()
    u=v.astype('<f4').view('<u4')
    return ((u+0x7fff+((u>>16)&1))>>16).astype('<u2')
def donor(site,u):
    import mlx.core as mx
    y=mx.array(u).view(mx.bfloat16).reshape(1,1,-1)
    if site=='r24':return {(24,'residual'):y}
    j=(int(site[1:])-1)*256
    return {(20,'heads'):mx.pad(y,((0,0),(0,0),(j,4096-j-256)))}
def batches():
    yield from prior()
    for t in lines(REQ):yield t,None
def put(bank,t,saved):
    for site,(i,k) in SITES.items():
        if site=='r24':u=bits(saved[i,k])
        else:
            j=(int(k[1:])-1)*256
            u=bits(saved[i,'heads'][...,j:j+256])
        bank[tag(t)+'_'+site]=u
def apply(m,t,bank,shifts):
    results={}
    for arm,(site,v) in shifts[t['cue']].items():
        src=bank[tag(t)+'_'+site]
        x=src if v is None else round16(f64(src)+v)
        z=m.run(m.state,donor(site,x),[SITES[site]])
        assert z['events'][0]['before']==fingerprint(src) and z['events'][0]['after']==fingerprint(x)
        results[arm]=z
    return results
def check_record(r,t,reference,data):
    assert all(r[f]==t[f] for f in ['id','suite','key','goal','cue'])
    validate(t['q'],r['base'])
    if reference is not None:assert r['base']==reference and r['neutral'] is None
    else:
        validate(t['neutral'],r['neutral'])
        for k,a in [('base','q'),('neutral','neutral')]:
            v=r[k];assert key([t[a],v['rendered'],v['input_ids']])==data[tag(t)][a]
    for v in r['patches'].values():assert choose(v['logits'])==v['action']
    a=r['patches']['identity']
    assert all(r['base'][k]==a[k] for k in ('logits','action','top_id','top'))
def collect(data):
    assert not V.exists()
    rows=lines(F) if F.exists() else []
    assert len(rows)<=288
    import mlx.core as mx
    with np.load(DELTA,allow_pickle=False) as f:shifts={c:offsets(f,c) for c in ('east','south')}
    bank={}
    with Replay() as m, Harness() as h, F.open('a') as out:
        for n,(t,reference) in enumerate(batches()):
            if n<len(rows):
                check_record(rows[n],t,reference,data)
                _,saved=m.base(rows[n]['base']);put(bank,t,saved)
                continue
            if reference is not None:
                base=reference;neutral=None;m.base(reference)
            else:
                m.mode='pass';m.pos=-1
                neutral=h.proposal(t['neutral'],m.local)
                m.mode='base';m.pos=-1;m.state={};m.saved={}
                base=h.proposal(t['q'],m.local)
                assert m.pos==16 and len(m.state)==len(m.saved)==32
            put(bank,t,m.saved)
            row={k:t[k] for k in ('id','suite','key','cue','goal')}
            row.update(base=base,neutral=neutral,patches=apply(m,t,bank,shifts))
            check_record(row,t,reference,data)
            write(out,row)
            del m.state,m.saved
            if n%4==3:print(datetime.now(timezone.utc).isoformat(),n+1,tag(t),flush=True)
    assert len(bank)==864
    with V.open('xb') as f:np.savez_compressed(f,**bank)
def check(mode):
    data=lock('verify')
    h={p.name:sha(p) for p in (I/'causal.py',I/'independent.py',I/'plan.md',LOCK,DELTA,REQ)}
    if mode=='freeze':
        assert not F.exists() and not V.exists()
        save(K,dict(files=h,utc=datetime.now(timezone.utc).isoformat()))
    assert h==load(K)['files']
    if mode=='run':collect(data)
    if mode!='freeze':
        pairs=list(batches());assert len(pairs)==288
        for r,(t,ref) in zip(lines(F),pairs,strict=True):check_record(r,t,ref,data)
        assert V.exists()
    print('PASS causal',mode,flush=True)
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('freeze','run','verify')
    check(sys.argv[1])
