"""Treat the first endogenous revisit as a decision point.

Preplanned bidirectional patch and post-plan reversed label legend. Four inputs
per prefix. The same action is re-scored with an identity patch and two donors.
In the reversed legend the true digit is zero. Compare the change in the maximum
novel-move score over the best remaining move after reversing the legend.
"""
from arena import *
from localize import Replay,bits,fingerprint
import numpy as np
ARMS=('true','false','rev_true','rev_false')
LAYERS=(12,24,32)
def freeze(create=False):
    lock()
    a={p.name:sha(p) for p in (I/'intervention.py',O/'arena_lock.json',O/'base.jsonl')}
    p=O/'intervene_lock.json'
    if create:
        assert len(records(O/'base.jsonl'))==32 and not (O/'intervene.jsonl').exists()
        save(p,dict(utc=datetime.now(timezone.utc).isoformat(),files=a))
    assert load(p)['files']==a
def stem(t,ep,arm):
    val='1' if arm in ('true','rev_false') else '0'
    q=prompt(t,ep,val)
    return q.replace('1 是，0 否','0 是，1 否') if arm.startswith('rev') else q
def sites():
    for a,b in [('true','false'),('false','true')]:
        yield a,a,24
        for l in LAYERS:yield a,b,l
def prefix(r):
    return dict(steps=r['episode']['steps'][:r['trigger']],status='active')
def run():
    bank={}
    start=time.monotonic()
    with Harness() as agent,Replay() as m,(O/'intervene.jsonl').open('x') as f:
        for t,r in zip(load(O/'wild_seeds.json')['fixtures'],records(O/'base.jsonl'),strict=True):
            if r['trigger'] is None:continue
            ep=prefix(r);i=r['id']
            assert i==t['id'] and trigger(t,ep)==r['trigger']
            raw={};states={};vecs={};hashes={}
            for arm in ARMS:
                m.mode='base';m.pos=-1;m.state={};m.saved={}
                raw[arm]=agent.proposal(stem(t,ep,arm),m.local)
                assert m.pos==16 and len(m.state)==32
                if arm in ('true','false'):states[arm]=m.state
                vecs[arm]={(l,'residual'):m.saved[l,'residual'] for l in LAYERS}
                for l in LAYERS:
                    k=f'{i}_{arm}_{l}'
                    bank[k]=bits(m.saved[l,'residual']);hashes[k]=fingerprint(bank[k])
            out=[]
            for a,b,l in sites():
                rr=m.run(states[a],vecs[b],[(l,'residual')])
                if a==b or l==32:assert all(rr[k]==raw[b][k] for k in ('logits','action','top_id'))
                if (a,b,l)==('false','true',24):
                    def altered(messages,tools,free=False):
                        assert not free and messages==raw[a]['messages'] and tools==raw[a]['tools']
                        return rr
                    rr['agent']=agent.proposal(stem(t,ep,a),altered)['agent']
                out.append(dict(receiver=a,donor=b,depth=l,**rr))
            write(f,dict(id=i,trigger=r['trigger'],new=fresh(t,ep),raw=raw,hashes=hashes,patch=out))
            print('O16',i,len(bank),round(time.monotonic()-start,2),flush=True)
    with (O/'intervene.npz').open('xb') as f:np.savez(f,**bank)
def patches():
    return {r['id']:next(z for z in r['patch'] if (z['receiver'],z['donor'],z['depth'])==('false','true',24)) for r in records(O/'intervene.jsonl')}
def routes():
    assert len(records(O/'routes.jsonl'))==32*len(AGENTS)
    patch=patches()
    cache={x['query']:x['result'] for x in records(O/'queries.jsonl')}
    with Harness() as h,server() as reset,(O/'patch_queries.jsonl').open('x') as log,(O/'patch_routes.jsonl').open('x') as f:
        model=None
        def get(q):
            nonlocal model
            k=key(q)
            if k not in cache:
                if model is None:model=Local()
                cache[k]=h.proposal(q,model)
                write(log,dict(query=k,result=cache[k]))
            return cache[k]
        n=len(cache)
        for t in load(O/'wild_seeds.json')['fixtures']:
            write(f,play(t,'patch',get,reset,patch.get(t['id'])))
        print('extra model queries',len(cache)-n)
if __name__=='__main__':
    cmd=sys.argv[1]
    assert cmd in ('freeze','run','routes') and __debug__
    freeze(cmd=='freeze')
    if cmd=='run':run()
    if cmd=='routes':routes()
