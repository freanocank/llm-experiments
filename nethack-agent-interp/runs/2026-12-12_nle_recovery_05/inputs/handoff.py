"""Exploratory downstream test of the single L24 swap after inspecting its logits.
Replay four one-shot conditions: inverted labels, valid into inverted, inverted
into valid, unfilled. A cached prefix is followed by agent decisions on each
branch's own true observations. Submit the two patched choices to dsh as well.
"""
from repeat import *
from evaluate import rows
NEW=['inverted','repair','corrupt','word']
def seal(create):
    freeze_repeat(False)
    files=[I/'handoff.py',O/'repeat_queries.jsonl',O/'repeat_lock.json',O/'cuepatch_calls.jsonl',O/'cuepatch_lock.json',O/'advice.jsonl']
    x={p.name:sha(p) for p in files};p=O/'handoff_lock.json'
    if create:save(p,dict(utc=datetime.now(timezone.utc).isoformat(),files=x))
    assert load(p)['files']==x
def getrow(i,arm,raw,patch):
    a={'repair':'inverted','corrupt':'valid'}.get(arm,arm)
    b={'repair':'valid','corrupt':'inverted'}.get(arm)
    x=raw[i][a]
    if b: y=next(q for q in patch[i] if (q['receiver'],q['donor'],q['depth'])==(a,b,24))
    else:y=x
    return x,y
def run_or_check(mode):
    do=mode=='run'; tc=tokcheck() if mode=='tokenizer' else None
    maps=load(O/'wild_seeds.json')['fixtures']
    raw={r['id']:r['answers'] for r in rows('advice')}
    patch={r['id']:r['patch'] for r in rows('cuepatch_calls')}
    pool=cache()
    pool.update({x['query']:x['result'] for x in rows('repeat_queries')})
    seen=set();extra=set()
    from contextlib import ExitStack
    with ExitStack() as ctx:
        if mode in ('native','run'):reset=ctx.enter_context(server())
        if do:
            agent=ctx.enter_context(Harness());model=None
            log=ctx.enter_context((O/'handoff_queries.jsonl').open('x'))
            output=ctx.enter_context((O/'handoff_routes.jsonl').open('x'))
        else:
            for x in rows('handoff_queries'):
                assert x['query'] not in pool
                pool[x['query']]=x['result'];extra.add(x['query'])
            stored=rows('handoff_routes')
            assert len(stored)==32*len(NEW)
            lookup={(r['id'],r['arm']):r for r in stored}
        results={}
        for arm in NEW:
            outcomes=Counter();hit=[]
            for t,base in zip(maps,rows('base'),strict=True):
                i=t['id'];j=base['trigger']
                if do:
                    acts=[];ep=reset(t,acts);trace=[]
                    while ep['status']=='active':
                        if len(acts)==j:
                            x,y=getrow(i,arm,raw,patch)
                            if arm in ('repair','corrupt'):
                                def replay(messages,tools,free):
                                    assert not free and messages==x['messages'] and tools==x['tools']
                                    return dict(y)
                                receipt=agent.proposal(x['messages'][1]['content'],replay)['agent']
                            else:receipt=x['agent']
                            ref=key(x['messages'][1]['content'])
                        else:
                            q=prompt(t,ep);ref=key(q)
                            if ref not in pool:
                                if model is None:model=Local()
                                pool[ref]=agent.proposal(q,model)
                                write(log,dict(query=ref,result=pool[ref]))
                                extra.add(ref)
                            y=pool[ref];receipt=y['agent']
                        trace.append(dict(query=ref,agent=receipt))
                        acts.append(y['action']);ep=reset(t,acts)
                    r=dict(id=i,arm=arm,actions=acts,trace=trace,episode=ep)
                    write(output,r)
                else:r=lookup[i,arm]
                if mode=='native':assert reset(t,r['actions'])==r['episode']
                steps=r['episode']['steps']
                if j is None:assert base['episode']==r['episode']
                else:
                    assert steps[:j]==base['episode']['steps'][:j]
                    outcomes['new']+=int(steps[j]['position'] not in [t['start']]+[z['position'] for z in steps[:j]])
                for n,(a,u,z) in enumerate(zip(r['actions'],r['trace'],steps,strict=True)):
                    if n==j:
                        x,y=getrow(i,arm,raw,patch)
                        assert u['query']==key(x['messages'][1]['content'])
                    else:
                        q=prompt(t,dict(steps=steps[:n],status='active'))
                        assert u['query']==key(q)
                        y=pool[key(q)]
                        if key(q) not in seen:verify_model(y,q,tc)
                        seen.add(key(q))
                    assert u['agent']==dict(type='result',requested=1,actions=[a]) and a==z['direction']==y['action']==choose(y['logits'])
                outcomes['attempts']+=len(steps)
                outcomes['bumps']+=sum(not z['moved'] for z in steps)
                if r['episode']['status']=='goal':hit.append(i)
            results[arm]=dict(**outcomes,success=len(hit),ids=hit)
            print(arm,results[arm],flush=True)
        assert extra<=seen
        dest=O/'handoff_summary.json'
        if do:save(dest,results)
        assert load(dest)==results
        print('PASS handoff',len(extra),'new queries')
if __name__=='__main__':
    mode=sys.argv[1]
    assert mode in ['freeze','run','verify','native','tokenizer'] and __debug__
    seal(mode=='freeze')
    if mode!='freeze':run_or_check(mode)
