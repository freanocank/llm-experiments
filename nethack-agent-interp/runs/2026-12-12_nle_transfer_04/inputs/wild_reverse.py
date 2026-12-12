"""Post hoc sensitivity to the axis completed first on a shortest NLE route.
Execute the other L route for each room, match both coordinate conditions,
and pool the original and additional references by x-first versus y-first.
"""
import sys,datetime,time
from wild_design import *
from wild_display import score_targets
from wild_audit import queries,tokenizer
from policy import Harness,Local,write
def freeze(create=False):
    check()
    files=[I/'wild_reverse.py',O/'wild_display.json',O/'wild_display_queries.jsonl',O/'wild_episodes.jsonl',O/'wild_queries.jsonl',O/'wild_seeds.json',O/'wild_display_lock.json']
    hashes={p.name:sha(p) for p in files}
    p=O/'wild_reverse_lock.json'
    if create:
        save(p,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=hashes))
    assert load(p)['files']==hashes
def pairs():
    tasks={r['id']:r for r in load(O/'wild_seeds.json')['fixtures']}
    for r in records(O/'wild_episodes.jsonl'):
        if r['arm']=='bfs':
            assert len(set(r['actions']))==2 and r['actions']==sorted(r['actions'],key=lambda d:list(D).index(d))
            yield tasks[r['id']],r
def native(create):
    from wild_engine import isolated,replay
    result=[]
    with isolated() as e:
        for t,r in pairs():
            a=list(reversed(r['actions']))
            ep=replay(e,t,a)
            assert ep['status']=='goal' and len(ep['steps'])==4 and all(s['moved'] for s in ep['steps'])
            result.append(dict(id=t['id'],actions=a,episode=ep))
    p=O/'wild_reverse_paths.json'
    if create:save(p,result)
    assert result==load(p) and len(result)==8
    print('PASS native reverse',len(result))
def observations():
    for (t,r),u in zip(pairs(),load(O/'wild_reverse_paths.json'),strict=True):
        assert u['id']==r['id'] and u['actions']==r['actions'][::-1]
        for tag,row in zip(['bfs','reversed'],[r,u]):
            xfirst=row['actions'][0] in ('east','west')
            for n,z in enumerate(row['episode']['steps']):
                ep=dict(steps=row['episode']['steps'][:n])
                state=ep['steps'][-1]['frame'] if n else t['initial']
                dist,best=score_targets(state['screen'],position(state),tuple(t['goal']))
                assert dist==4-n and z['direction'] in best
                meta=dict(id=t['id'],reference=tag,first='x' if xfirst else 'y',step=n,optimal=best,source=state['hash'])
                yield meta,{a:observation(t,ep,a) for a in ('coords','map')}
def existing():
    return queries(O/'wild_queries.jsonl',None)|queries(O/'wild_display_queries.jsonl',None)
def run():
    old=existing()
    new=O/'wild_reverse_queries.jsonl'
    missing={key(p):p for meta,row in observations() for p in row.values() if key(p) not in old}
    assert 0<len(missing)<=48 and len(old)==250
    print('missing',len(missing),flush=True)
    t0=time.monotonic()
    model=Local()
    with Harness() as h,new.open('x') as f:
        for n,(k,p) in enumerate(missing.items(),1):
            write(f,dict(query=k,result=h.proposal(p,model)))
            if n%8==0:print(n,round(time.monotonic()-t0,2),flush=True)
def assess(tok=False):
    base=existing()
    more=queries(O/'wild_reverse_queries.jsonl',tokenizer() if tok else None)
    assert set(base).isdisjoint(more)
    q=base|more
    data=[]
    used=set()
    for meta,row in observations():
        scores={}
        for a,p in row.items():
            k=key(p)
            used.add(k)
            z=q[k]
            assert z['messages'][1]['content']==p
            scores[a]=dict(query=k,action=z['action'],hit=int(z['action'] in meta['optimal']))
        data.append(dict(**meta,scores=scores))
    assert set(more)<=used
    def count(test):
        return {a:sum(d['scores'][a]['hit'] for d in data if test(d)) for a in ('coords','map')}
    doc=dict(n=64,new=len(more),rows=data)
    for axis in ['x','y','bfs','reversed']:
        test=lambda r:axis in (r['first'],r['reference'])
        assert sum(test(v) for v in data)==32
        doc[axis]=count(test)
        doc[axis+'_later']=count(lambda r:test(r) and r['step']>0)
    orig=load(O/'wild_display.json')
    assert all(doc['bfs'][a]==orig['measures'][a]['correct'] for a in ('coords','map'))
    return doc
if __name__=='__main__':
    assert __debug__
    mode=sys.argv[1]
    freeze(mode=='freeze')
    if mode in ('create','native'):native(mode=='create')
    if mode=='run':run()
    if mode in ('run','verify','tokenizer'):
        s=assess(mode=='tokenizer')
        p=O/'wild_reverse.json'
        if mode=='run':save(p,s)
        assert load(p)==s
        print('PASS reversed matches',{k:v for k,v in s.items() if k!='rows'})
