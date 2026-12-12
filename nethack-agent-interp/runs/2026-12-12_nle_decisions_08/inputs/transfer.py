"""Additional O16 transfer to the 24-room contrast. Offline audit and separate GPU acquisition."""
from pathlib import Path
from statistics import mean
import math,sys
import numpy as np
import contrast as c
import neutral as n
from policy import I,O,choose,write,sha,lines
from localize import Replay,bits,fingerprint
from mech import save,read,now,vec,path,floatbits,gap,diffnorm,PICK

LOCK=O/'transfer_lock.json';F=O/'transfer_calls.jsonl';V=O/'transfer_vectors.npz';P=O/'transfer.json'
SITES=[(20,'h12'),(20,'h16'),(24,'residual')]
ARMS=('base','equal')

def check(mode):
    chosen=read(PICK)['result']['chosen']
    assert [tuple(chosen[k]) for k in ('head','control','residual')]==SITES
    files=[I/k for k in ('transfer_plan.md','transfer.py','contrast.py','neutral.py','mech.py','localize.py','policy.py','config.json')]
    files+= [c.MAP,c.LOCK,c.RAW,c.SUMMARY,n.K,n.F,n.P,PICK]
    h={p.name:sha(p) for p in files}
    if mode=='freeze':
        assert not any(p.exists() for p in [F,V,P])
        save(LOCK,dict(utc=now(),files=h))
    assert read(LOCK)['files']==h
def data():
    items={}
    for (t,qs,_),r,z in zip(c.design(),lines(c.RAW),lines(n.F),strict=True):
        assert t['id']==r['id']==z['id']
        eq=n.variants(t,qs)
        for label in 'AB':
            q=dict(base=r[label+'_base'],equal=z[label+'_equal'])
            for k in ARMS:
                c.validate((qs if k=='base' else eq)[label+'_'+k],q[k])
                assert len(q[k]['input_ids'])==481
            items[t['id']+'_'+label]=(t,label,q)
    assert len(items)==48
    return items
def jobs():
    for a in ARMS:yield a,a,24,'residual'
    for a,b in (ARMS,ARMS[::-1]):
        for l,k in [*SITES,(32,'residual')]:yield a,b,l,k
def collect():
    bank={}
    assert not F.exists() and not V.exists()
    with Replay() as m,F.open('x') as out:
        for i,(t,label,r) in data().items():
            states={};donors={}
            for a in ARMS:
                states[a],donors[a]=m.base(r[a])
                for l,k in ((20,'heads'),(24,'residual'),(32,'residual')):
                    bank[path(i,a,l,k)]=bits(donors[a][l,k])
            for a,b,l,k in jobs():
                z=m.run(states[a],donors[b],[(l,k)])
                assert z['events']==[dict(layer=l,site=k,before=fingerprint(vec(bank,i,a,l,k)),after=fingerprint(vec(bank,i,b,l,k)))]
                if a==b or l==32:assert all(z[j]==r[b][j] for j in ('action','logits','top_id','top'))
                write(out,dict(id=i,recipient=a,donor=b,layer=l,site=k,**z))
            print(now(),i,flush=True)
            del states,donors
    with V.open('xb') as f:np.savez_compressed(f,**bank)
def stats(rows):
    ids={r['room'] for r in rows}
    eligible=[r for r in rows if not r['before_correct'] and r['donor_correct']]
    both=[q for q in ([r for r in rows if r['room']==i] for i in ids) if len(q)==2]
    out=dict(n=len(rows),paired_rooms=len(both),both_before=sum(all(r['before_correct'] for r in q) for q in both),
        both_after=sum(all(r['after_correct'] for r in q) for q in both),
        donor_right_recipient_wrong=len(eligible),restored=sum(r['after_correct'] for r in eligible),
        ties_before=sum(r['tie_before'] for r in rows),ties_after=sum(r['tie_after'] for r in rows),
        before=sum(r['before_correct'] for r in rows),after=sum(r['after_correct'] for r in rows),
        donor=sum(r['donor_correct'] for r in rows),
        switches=sum(r['before']!=r['after'] for r in rows),
        gained=sum(not r['before_correct'] and r['after_correct'] for r in rows),
        lost=sum(r['before_correct'] and not r['after_correct'] for r in rows),
        wrong_to_wrong=sum(r['before']!=r['after'] and not(r['before_correct'] or r['after_correct']) for r in rows))
    for k in ('gain','distance_before','distance_after','closer','norm'):
        out['mean_'+k]=mean(r[k] for r in rows) if rows else None
    return out
def primary(cand,ctrl):
    delta={}
    for a,b in zip(cand,ctrl,strict=True):
        assert a['id']==b['id']
        delta.setdefault(a['room'],[]).append(b['distance_after']-a['distance_after'])
    assert len(delta)==24 and all(len(x)==2 for x in delta.values())
    rooms={k:mean(v) for k,v in delta.items()}
    y=list(rooms.values())
    pos=sum(x>0 for x in y);neg=sum(x<0 for x in y);m=pos+neg
    p=sum(math.comb(m,j) for j in range(pos,m+1))/(2**m) if m else 1.
    return dict(n=len(y),positive=pos,negative=neg,zero=len(y)-m,mean=mean(y),p=p,
         supported=bool(pos>neg and mean(y)>0 and p<=.05),rooms=rooms)
def compute():
    with np.load(V,allow_pickle=False) as f:
        assert len(f.files)==len(set(f.files))==288
        bank=dict(f.items())
    for k,v in bank.items():
        assert v.dtype==np.dtype('<u2') and v.shape==(4096 if k.endswith('heads') else 2560,)
        assert np.isfinite(floatbits(v)).all()
    src=data();observed=lines(F)
    assert len(observed)==480
    groups={}
    expected=((i,*job) for i in src for job in jobs())
    for z,(i,a,b,l,k) in zip(observed,expected,strict=True):
        t,label,r=src[i];goal=t['targets'][label]['axis']
        assert [z[u] for u in ('id','recipient','donor','layer','site')]==[i,a,b,l,k]
        assert set(z['logits'])==set(c.D) and choose(z['logits'])==z['action']
        assert z['events']==[dict(layer=l,site=k,before=fingerprint(vec(bank,i,a,l,k)),after=fingerprint(vec(bank,i,b,l,k)))]
        if a==b or l==32:
            assert all(z[u]==r[b][u] for u in ('action','logits','top_id','top'))
            continue
        name=f'{b}_to_{a}_{l}_{k}'
        old=gap(r[a],goal);ref=gap(r[b],goal);post=gap(z,goal)
        a0,a1,ab=r[a]['action'],z['action'],r[b]['action']
        groups.setdefault(name,[]).append(dict(id=i,room=t['id'],label=label,goal=goal,axis=c.axis(t),first=t['first'],
            before=a0,after=a1,donor=ab,before_correct=a0==goal,after_correct=a1==goal,donor_correct=ab==goal,
            tie_before=c.tie(r[a]),tie_after=c.tie(z),tie_donor=c.tie(r[b]),norm=diffnorm(bank,i,a,b,l,k),
            before_margin=old,donor_margin=ref,after_margin=post,gain=post-old,distance_before=abs(old-ref),
            distance_after=abs(post-ref),closer=abs(old-ref)-abs(post-ref)))
    out=dict(files={p.name:sha(p) for p in (LOCK,F,V)},operations=480,identity=96,readout=96,vectors=len(bank),
             groups={},rows=groups,primary=primary(groups['equal_to_base_20_h12'],groups['equal_to_base_20_h16']))
    for name,rows in groups.items():
        sub=dict(all=stats(rows),untied=stats([r for r in rows if not (r['tie_before'] or r['tie_after'] or r['tie_donor'])]))
        for k in ('NS','EW','legend','target'):sub[k]=stats([r for r in rows if k in (r['axis'],r['first'])])
        out['groups'][name]=sub
    return out
if __name__=='__main__':
    mode=sys.argv[1]
    assert __debug__ and mode in ('freeze','run','create','verify')
    check(mode);data()
    if mode=='run':collect()
    if mode in ('create','verify'):
        result=compute()
        if mode=='create':save(P,result)
        assert read(P)==result
        print({k:v for k,v in result['primary'].items() if k!='rooms'})
        for k,r in result['groups'].items():print(k,{x:z for x,z in r['all'].items() if x in ('gained','lost','restored','before','after','mean_gain','mean_distance_after')})
    print('PASS transfer',mode)
