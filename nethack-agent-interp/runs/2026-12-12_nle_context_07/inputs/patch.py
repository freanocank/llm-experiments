"""Bidirectional paired O16 residual replacement on the 12 planned starts."""
import json,sys,itertools
from datetime import datetime,timezone
from statistics import mean
import numpy as np
from context import I,O,LOCK,DATA,lines,sha,fixtures,main_axis,key,load,save,freeze,choose,write,validate,pair
from localize import Replay,bits,fingerprint

K=O/'patch_lock.json'
T=O/'residuals.npz'
A=O/'swaps.jsonl'
S=O/'patch.json'
LEVELS=(12,24,32)
VER=('base','edit')
def source():
    freeze('verify')
    with DATA.open() as f: rows=[json.loads(l) for l in itertools.islice(f,192)]
    assert len(rows)==192
    sample=[x for x in rows if x['style']=='fixed' and x['mask'] in ('000','111')]
    sample.sort(key=lambda x:(x['id'],x['mask']))
    starts=fixtures()[:12]
    for r,(t,m) in zip(sample,itertools.product(starts,('000','111')),strict=True):
        assert (r['id'],r['mask'])==(t['id'],m)
        for v,q in pair(t,'fixed',m).items():validate(q,r[v])
        yield t,r
def check(mode):
    meta=dict(rows=key([r for _,r in source()]),files={p.name:sha(p) for p in [I/'patch.py',I/'localize.py',LOCK]})
    if mode=='freeze':
        assert not any(p.exists() for p in (T,A,S))
        save(K,dict(utc=datetime.now(timezone.utc).isoformat(),inputs=meta))
    assert load(K)['inputs']==meta
def name(r,v,i):return '_'.join([r['id'],r['mask'],v,str(i)])
def specs():
    for a,b in (VER,VER[::-1]):
        yield a,a,24
        for i in LEVELS:yield a,b,i
def collect():
    assert not T.exists() and not A.exists()
    bank={}
    with Replay() as model,A.open('x') as out:
        for t,r in source():
            donors={};states={}
            for v in VER:
                states[v],buf=model.base(r[v])
                donors[v]={(i,'residual'):buf[i,'residual'] for i in LEVELS}
                for i in LEVELS:bank[name(r,v,i)]=bits(buf[i,'residual'])
                del buf
            for a,b,i in specs():
                z=model.run(states[a],donors[b],[(i,'residual')])
                write(out,dict(id=r['id'],mask=r['mask'],recipient=a,donor=b,layer=i,**z))
            del donors,states
            print(t['id'],r['mask'],len(bank),flush=True)
    with T.open('xb') as f:np.savez_compressed(f,**bank)
def margin(r,d):
    z=r['logits']
    return z[d]-max(v for k,v in z.items() if k!=d)
def stats():
    with np.load(T,allow_pickle=False) as data:
        assert len(data.files)==144
        hashes={}
        for k,x in data.items():
            assert x.dtype==np.dtype('<u2') and x.ndim==1 and x.size>0
            hashes[k]=fingerprint(x)
    expected=[(t,r,*f) for t,r in source() for f in specs()]
    assert len(expected)==192
    groups={};width=x.size
    for z,(t,r,a,b,i) in zip(lines(A),expected,strict=True):
        assert [z[k] for k in ('id','mask','recipient','donor','layer')]==[r['id'],r['mask'],a,b,i]
        assert z['events']==[dict(layer=i,site='residual',before=hashes[name(r,a,i)],after=hashes[name(r,b,i)])]
        assert set(z['logits'])==set(r[a]['logits']) and z['action']==choose(z['logits'])
        if a==b or i==32:assert all(z[k]==r[b][k] for k in ('logits','top_id','top','action'))
        d='west' if main_axis(t) else 'north'
        group='_'.join(('NS' if main_axis(t) else 'EW',r['mask'],a,b,str(i)))
        groups.setdefault(group,[]).append(dict(delta=margin(z,d)-margin(r[a],d),donor_delta=margin(r[b],d)-margin(r[a],d),
            change=z['action']!=r[a]['action'],word=z['action']==d,correct=z['action']==t['axis'],
            match=z['action']==r[b]['action'],diff=r[a]['action']!=r[b]['action'],
            transfer=(r[a]['action']!=r[b]['action'] and z['action']==r[b]['action'])))
    out={}
    for g,vals in sorted(groups.items()):
        assert len(vals)==6
        out[g]={'n':len(vals),**{k:(mean if 'delta' in k else sum)(v[k] for v in vals) for k in vals[0]}}
    return dict(files={p.name:sha(p) for p in (T,A,K)},vectors=len(hashes),width=width,groups=out)
if __name__=='__main__':
    mode=sys.argv[1]
    assert __debug__ and mode in ('freeze','run','create','verify')
    check(mode)
    if mode=='run':collect()
    if mode in ('create','verify'):
        result=stats()
        if mode=='create':save(S,result)
        assert result==load(S)
        print('verified 144 vectors, 48 identity checks, 144 transfers incl. 48 final readouts')
    print('PASS patch',mode)
