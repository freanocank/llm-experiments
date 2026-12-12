"""One changed token on the irrelevant, all-zero coordinate axis. Offline paired swaps."""
from axes import text,seal,A
from decision import *
from localize import Replay,bits,fingerprint
import numpy as np
from collections import Counter
import math,itertools
TRIAL=O/'orthogonal_calls.jsonl'
TENS=O/'orthogonal_vectors.npz'
RESULTS=O/'orthogonal_swaps.jsonl'
LCK=O/'orthogonal_lock.json'
BLOCKS=(12,24,32)
def freeze(new=False):
    seal()
    files=[I/'orthogonal.py',I/'orthogonal.md',A,RAW,O/'axes_calls.jsonl',O/'axes.json']
    hashes={p.name:sha(p) for p in files}
    if new:
        assert not any(p.exists() for p in (TRIAL,TENS,RESULTS))
        save(LCK,dict(utc=datetime.now(timezone.utc).isoformat(),files=hashes))
    assert load(LCK)['files']==hashes
def data():
    for t,r in zip(fixtures()[32:64],lines(RAW)[32:64],strict=True):
        verify_one(t,r)
        v=t['axis'] in ('north','south')
        before=prompt(t,'tight')
        after=text(t,'x' if v else 'y')
        word='west' if v else 'north'
        assert before.replace('向东 x 增加' if v else '向南 y 增加','向西 x 增加' if v else '向北 y 增加')==after
        yield t,r['answers']['tight'],after,word
def collect():
    freeze()
    with Harness() as agent,TRIAL.open('x') as f:
        m=Local()
        for t,x,q,w in data():
            y=agent.proposal(q,m)
            write(f,dict(id=t['id'],word=w,answer=y))
            print('word',t['id'],flush=True)
def rows():
    for (t,x,q,w),r in zip(data(),lines(TRIAL),strict=True):
        assert (r['id'],r['word'])==(t['id'],w)
        y=r['answer'];validate(q,y)
        changes=[[j,a,b] for j,(a,b) in enumerate(zip(x['input_ids'],y['input_ids'],strict=True)) if a!=b]
        assert len(changes)==1
        yield t,w,{'base':x,'edit':y},changes[0]
def pairs():
    for a,b in [('base','edit'),('edit','base')]:
        for l in BLOCKS:yield a,b,l
        yield a,a,24
def swap():
    freeze()
    bank={}
    with Replay() as m, RESULTS.open('x') as f:
        for t,w,r,c in rows():
            i=t['id'];states={};donors={};h={};changes=[]
            for a in r:
                states[a],saved=m.base(r[a])
                donors[a]={}
                for l in BLOCKS:
                    k=f'{i}_{a}_{l}'
                    donors[a][l,'residual']=saved[l,'residual']
                    bank[k]=bits(saved[l,'residual'])
                    h[k]=fingerprint(bank[k])
            for a,b,l in pairs():
                z=m.run(states[a],donors[b],[(l,'residual')])
                if a==b or l==32:assert all(z[k]==r[b][k] for k in ('logits','action','top_id'))
                changes.append(dict(receiver=a,donor=b,layer=l,**z))
            write(f,dict(id=i,hashes=h,changes=changes,difference=c))
            print('swap',i,len(bank),flush=True)
    with TENS.open('xb') as f:np.savez(f,**bank)
def margin(r,w):return r['logits'][w]-max(v for d,v in r['logits'].items() if d!=w)
def tie(r):
    v=list(r['logits'].values())
    return v.count(max(v))>1
def analyze(mode):
    freeze()
    tally={};allkeys=set();items=[];groups={}
    with np.load(TENS,allow_pickle=False) as h:
        for (t,w,r,c),z in zip(rows(),lines(RESULTS),strict=True):
            i=t['id']
            assert z['id']==i and z['difference']==c
            for k,v in z['hashes'].items():
                assert h[k].dtype==np.uint16 and fingerprint(h[k])==v
                allkeys.add(k)
            arms={'edit':r['edit']}
            for (a,b,l),d in zip(pairs(),z['changes'],strict=True):
                assert [a,b,l]==[d['receiver'],d['donor'],d['layer']]
                assert d['events']==[dict(layer=l,site='residual',before=z['hashes'][f'{i}_{a}_{l}'],after=z['hashes'][f'{i}_{b}_{l}'])]
                assert d['action']==choose(d['logits'])
                if a==b or l==32:assert all(d[k]==r[b][k] for k in ('logits','action','top_id'))
                if a!=b:arms[a+'_'+str(l)]=d
            for name,y in arms.items():
                x=r['edit' if name.startswith('edit_') else 'base']
                ca=tally.setdefault(w,{}).setdefault(name,Counter())
                clean=not tie(x) and not tie(y)
                ca.update(dict(n=1,before=int(x['action']==w),after=int(y['action']==w),changed=int(x['action']!=y['action']),
                     gain=int(y['action']==w!=x['action']),loss=int(x['action']==w!=y['action']),
                     clean=int(clean),untied_changes=int(clean and x['action']!=y['action']),
                     old_before=int(x['action']==t['axis']),old_after=int(y['action']==t['axis']),
                     delta=margin(y,w)-margin(x,w)))
            label=t['axis']+str(t['distance'])
            groups.setdefault(w,Counter())[label]+=int(r['edit']['action']==w)-int(r['base']['action']==w)
            items.append(dict(id=i,word=w,axis=t['axis'],distance=t['distance'],changed_token=c,before=r['base']['action'],after=r['edit']['action'],
                              move24=arms['base_24']['action'],restore24=arms['edit_24']['action']))
        assert len(allkeys)==len(h.files)==192
    tests={}
    for w,c in tally.items():
        for x in c.values():assert x['n']==16;x['delta']/=16
        u=c['edit'];n=u['gain']+u['loss']
        p=min(1.,2*sum(math.comb(n,k) for k in range(min(u['gain'],u['loss'])+1))/2**n)
        g=list(groups[w].values());assert len(g)==4
        grouped=sum(abs(sum(a*b for a,b in zip(g,s)))>=abs(sum(g)) for s in itertools.product([-1,1],repeat=len(g)))/2**len(g)
        tests[w]=dict(p=p,grouped=grouped,counts=groups[w])
    doc=dict(n=32,arms=tally,tests=tests,items=items)
    dest=O/'orthogonal.json'
    if mode=='create':save(dest,doc)
    assert load(dest)==doc
    print('PASS orthogonal',len(items),len(allkeys),tests)
if __name__=='__main__':
    assert __debug__
    task=sys.argv[1]
    if task in ('create','verify'):analyze(task)
    else:{'freeze':lambda:freeze(True),'collect':collect,'swap':swap}[task]()
