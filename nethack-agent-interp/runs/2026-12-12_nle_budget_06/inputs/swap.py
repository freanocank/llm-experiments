"""Study 06 probes. Save real dsh calls, same-state swaps, and exact bfloat16 representations."""
from continuation import first32
from decision import *
import numpy as np
from localize import Replay,bits,fingerprint
from collections import Counter
AUX=O/'extra_calls.jsonl'
SW=O/'swap_calls.jsonl'
BANK=O/'swap_vectors.npz'
PIN=O/'swap_lock.json'
LAYERS=(12,24,32)
GROUPS=('numeric','oracle','direct')
def pair(group):
    stem='' if group=='numeric' else group+'_'
    return stem+'tight',stem+'slack'
def other(a):
    return a[:-5]+('slack' if a.endswith('tight') else 'tight')
def auxiliary(t,a):
    level=a.split('_')[-1]
    if a.startswith('cross'):
        return prompt(t,'oracle_'+other(level))[:-1]+str(budget(t,level))
    assert a.startswith('direct')
    preferred=[int((d==t['axis'])==(level=='tight')) for d in D]
    return prompt(t,level)+'\n已综合剩余步数和新格要求。请从下列标为 1 的方向中选择一步。\n'+fields(preferred)
def freeze(create=False):
    lock()
    h={x.name:sha(x) for x in [LOCK,I/'continuation.py',I/'mechanism.md',I/'swap.py']}
    h['first32']=key(first32())
    if create:
        assert not any(x.exists() for x in (AUX,SW,BANK))
        save(PIN,dict(utc=datetime.now(timezone.utc).isoformat(),files=h))
    assert load(PIN)['files']==h
def sites():
    for g in GROUPS:
        for recv in pair(g):
            for l in LAYERS:
                yield recv,other(recv),l
            yield recv,recv,24
def checkaux(t,r):
    assert t['id']==r['id'] and set(r['answers'])==set(pair('cross')+pair('direct'))
    for a,z in r['answers'].items():validate(auxiliary(t,a),z)
def collect():
    freeze()
    past=lines(AUX) if AUX.exists() else []
    with Harness() as agent,AUX.open('a') as f:
        m=Local()
        for j,t in enumerate(fixtures()[:32]):
            if j<len(past):
                checkaux(t,past[j]);continue
            ans={a:agent.proposal(auxiliary(t,a),m) for a in pair('cross')+pair('direct')}
            row=dict(id=t['id'],answers=ans)
            checkaux(t,row);write(f,row)
            print('extra',t['id'],flush=True)
def inputs():
    for t,r,x in zip(fixtures()[:32],first32(),lines(AUX),strict=True):
        checkaux(t,x)
        yield t,{**r['answers'],**x['answers']}
def run():
    freeze()
    bank={}
    with Replay() as m, SW.open('x') as f:
        for t,source in inputs():
            i=t['id']
            changes=[];h={}
            for g in GROUPS:
                states={};donors={}
                for a in pair(g):
                    states[a],saved=m.base(source[a])
                    donors[a]={}
                    for l in LAYERS:
                        k=f'{i}_{a}_{l}'
                        donors[a][l,'residual']=saved[l,'residual']
                        bank[k]=bits(saved[l,'residual'])
                        h[k]=fingerprint(bank[k])
                for a,b,l in sites():
                    if a not in states:continue
                    z=m.run(states[a],donors[b],[(l,'residual')])
                    if a==b or l==32:assert all(z[k]==source[b][k] for k in ('logits','action','top_id'))
                    assert z['events']==[dict(layer=l,site='residual',before=h[f'{i}_{a}_{l}'],after=h[f'{i}_{b}_{l}'])]
                    changes.append(dict(receiver=a,donor=b,layer=l,**z))
            write(f,dict(id=i,hashes=h,changes=changes))
            print('swap',i,len(bank),flush=True)
    with BANK.open('xb') as f:np.savez(f,**bank)
def margin(t,z):
    a=t['axis']
    return z['logits'][a]-max(v for d,v in z['logits'].items() if d!=a)
def tied(z):
    return list(z['logits'].values()).count(max(z['logits'].values()))>1
def analyze(mode):
    freeze()
    counters={};first={};hset=set();pairs={};flip=[]
    with np.load(BANK,allow_pickle=False) as data:
        for (t,raw),rec in zip(inputs(),lines(SW),strict=True):
            i=t['id']
            assert i==rec['id'] and len(rec['hashes'])==18
            for k,h in rec['hashes'].items():
                z=data[k]
                assert z.dtype==np.uint16 and z.ndim==1 and fingerprint(z)==h
                hset.add(k)
            for a,r in raw.items():
                if a.startswith('plain') or a=='hidden':continue
                row=first.setdefault(a,Counter())
                row.update(dict(n=1,old=int(r['action']==t['axis']),tie=int(tied(r)),margin=margin(t,r)))
                if a.startswith('cross'):
                    v=raw['oracle_'+other(a.split('_')[-1])]
                    assert sum(x!=y for x,y in zip(r['input_ids'],v['input_ids'],strict=True))==1
            for g in GROUPS+('cross',):
                a,b=pair(g)
                x,y=raw[a],raw[b]
                tx,ty=(z['action']==t['axis'] for z in (x,y))
                clean=not(tied(x) or tied(y))
                row=pairs.setdefault(g,Counter())
                row.update(dict(both=int(tx and not ty),reverse=int(ty and not tx),changed=int(x['action']!=y['action']),
                                untied=int(clean),both_untied=int(tx and not ty and clean),margin_gap=margin(t,x)-margin(t,y)))
            for (a,b,l),r in zip(sites(),rec['changes'],strict=True):
                assert (a,b,l)==(r['receiver'],r['donor'],r['layer'])
                assert r['events']==[dict(layer=l,site='residual',before=rec['hashes'][f'{i}_{a}_{l}'],after=rec['hashes'][f'{i}_{b}_{l}'])]
                assert r['action']==choose(r['logits'])
                if a==b or l==32:assert all(r[k]==raw[b][k] for k in ('logits','action','top_id'))
                if a==b:continue
                old=int(r['action']==t['axis'])
                was=int(raw[a]['action']==t['axis'])
                delta=margin(t,r)-margin(t,raw[a])
                clean=not(tied(r) or tied(raw[a]))
                row=counters.setdefault(f'{a}_{l}',Counter())
                row.update(dict(n=1,old=old,gain=int(old>was),loss=int(old<was),changed=int(r['action']!=raw[a]['action']),
                      same_donor=int(r['action']==raw[b]['action']),delta=delta,plus=int(delta>0),minus=int(delta<0),
                      tied=int(tied(r)),clean_n=int(clean),clean_change=int(clean and old!=was),
                      feasible=int(a.endswith('slack') or old)))
                if old!=was and l==24:flip.append([i,a,raw[a]['action'],r['action'],clean])
        assert len(hset)==len(data.files)==576
    for v in first.values():v['margin']/=32
    for v in pairs.values():v['margin_gap']/=32
    for v in counters.values():v['delta']/=32
    doc=dict(n=32,saved=576,forwards=192,recomputations=768,first=first,pairs=pairs,patch=counters,flips=flip)
    dest=O/'swap_summary.json'
    if mode=='create':save(dest,doc)
    assert load(dest)==doc
    print('PASS 576 vectors, 768 swaps, 192 identity and 192 final block checks')
if __name__=='__main__':
    assert __debug__
    task=sys.argv[1]
    assert task in {'freeze','collect','run','create','verify'}
    if task in ('create','verify'):analyze(task)
    else:{'freeze':lambda:freeze(True),'collect':collect,'run':run}[task]()
