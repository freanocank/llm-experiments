"""Post hoc policy trial after the matched-route diagnosis. Intervene exactly
once at each floor entrance. Continue either with raw actions or the fixed
N,E,S,W depth-first wrapper. All episodes use the same tasks and horizon.
"""
import sys,json,datetime
from contextlib import ExitStack
from policy import I,O,lines,write,Local,Harness,choose
from maps import question,point,go
from long import Engine,cache,key,obs,choose_step,tasks
from lock import R,sha,check
def lock(create=False):
    d={str(p.relative_to(R)):sha(p) for p in [I/'first_only.py',R/'route-lock.json',O/'route_probe_summary.json',O/'long_decisions.jsonl']}
    d['long-lock.json']=check('long')
    p=R/'first-only-lock.json'
    if create:
        assert not (O/'first_only.jsonl').exists()
        with p.open('x') as f:json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=d),f,indent=2)
    assert json.loads(p.read_bytes())['files']==d
def simulate_first(t,arm,lookup,e=None,ref=None):
    a=[]
    v=set()
    stack=[]
    first=True
    s=e.get(t,[]) if e else ref['episode']
    while len(a)<t['budget']:
        state=s['steps'][len(a)-1] if a else s['initial']
        if state['done']:break
        if first:
            g=obs(state)
            d=lookup('steer',g)['action']
            p=point(g,'@')
            assert p==(4,4) and go(g,p,d)!=p
            v.add(p)
            stack.append(d)
        else:d,_=choose_step(state,arm,lookup,v,stack)
        first=d=='down'
        a.append(d)
        if e:
            prev=s
            s=e.get(t,a)
            assert prev['steps']==s['steps'][:-1] and prev['initial']==s['initial']
    assert a==[r['action'] for r in s['steps']]
    return dict(task=t,arm=arm,actions=a,episode=s,down=s['depth']==2,success=s['success'],bumps=sum(not z['moved'] for z in s['steps']))
def run(create=False,native=False):
    c=cache()
    for r in lines(O/'long_decisions.jsonl'):
        c[r['arm']][r['query']]=r['result']
    extra=O/'first_extra.jsonl'
    p=O/'first_only.jsonl'
    pairs=[(t,a) for t in tasks() for a in ['raw','fixed']]
    with ExitStack() as stack:
        if create:
            e=stack.enter_context(Engine())
            model=Local()
            agent=stack.enter_context(Harness())
            raw=stack.enter_context(extra.open('x'))
            led=stack.enter_context(p.open('x'))
        def lookup(a,g):
            k=key(g)
            if k not in c[a]:
                assert create and a=='raw'
                r=agent.proposal(question(g),model)
                write(raw,dict(query=k,grid=g,result=r))
                c[a][k]=r
            return c[a][k]
        if create:
            write(raw,dict(type='header',scope='Only previously unobserved raw proposals'))
            for t,a in pairs:write(led,simulate_first(t,a,lookup,e))
        else:
            for q in lines(extra)[1:]:
                r=q['result']
                assert q['query']==key(q['grid']) and q['query'] not in c['raw']
                assert r['messages'][1]['content']==question(q['grid']) and r['agent']['actions']==[r['action']]==[choose(r['logits'])]
                c['raw'][q['query']]=r
            if native:e=stack.enter_context(Engine())
            for (t,a),r in zip(pairs,lines(p),strict=True):
                assert r==simulate_first(t,a,lookup,ref=r)
                if native:assert e.get(t,r['actions'])==r['episode']
    for a in ('raw','fixed'):
        rows=[r for r in lines(p) if r['arm']==a]
        print('PASS first only',a,len(rows),{k:sum(r[k] for r in rows) for k in ('down','success','bumps')})
if __name__=='__main__':
    assert sys.argv[1:] in (['freeze'],['run'],['verify'],['native'])
    lock(sys.argv[1]=='freeze')
    if sys.argv[1]=='run':run(True)
    if sys.argv[1]!='freeze':run(False,sys.argv[1]!='verify')
