"""Exploratory repeated rescue after the one-time directional hint trial.

The monitor triggers exactly when the current position appears in the previous
list. It never chooses, forbids or changes a direction. Compare masked text to the
one-shot version, with at most eight single steps per room. Reuse exact prompts.
"""
from advice import *
from evaluate import verify_model,tokcheck
def freeze_repeat(new):
    setup(False)
    path=O/'repeat_lock.json'
    hashes={x.name:sha(x) for x in (I/'repeat.py',O/'advice_lock.json',O/'advice.jsonl',O/'advice_routes.jsonl',O/'advice_queries.jsonl',O/'queries.jsonl',O/'patch_queries.jsonl')}
    if new:save(path,dict(utc=datetime.now(timezone.utc).isoformat(),files=hashes))
    assert load(path)['files']==hashes
def cache():
    a={x['query']:x['result'] for f in ['queries','patch_queries','advice_queries'] for x in records(O/(f+'.jsonl'))}
    for x in records(O/'advice.jsonl'):
        q=x['answers']['valid']
        a[key(q['messages'][1]['content'])]=q
    return a
def text(t,ep):
    pts=points(t,ep)
    if pts[-1] in pts[:-1]:return cue(t,ep,'valid'),True
    return prompt(t,ep),False
def collect_repeat():
    a=cache()
    with Harness() as h,server() as reset,(O/'repeat_queries.jsonl').open('x') as log,(O/'repeat_routes.jsonl').open('x') as out:
        m=Local()
        for t in load(O/'wild_seeds.json')['fixtures']:
            acts=[];trace=[];ep=reset(t,[])
            while ep['status']=='active':
                msg,mask=text(t,ep)
                k=key(msg)
                if k not in a:
                    a[k]=h.proposal(msg,m)
                    write(log,dict(query=k,result=a[k]))
                d=a[k]['action']
                trace.append(dict(query=k,mask=mask,action=d))
                acts.append(d)
                z=reset(t,acts)
                assert z['steps'][:-1]==ep['steps']
                ep=z
            write(out,dict(id=t['id'],arm='repeat',episode=ep,actions=acts,trace=trace))
            print('repeat',t['id'],len(a),flush=True)
def verify_repeat(mode):
    a=cache();previous=set(a);used=set()
    tc=tokcheck() if mode=='tokenizer' else None
    for z in records(O/'repeat_queries.jsonl'):
        assert z['query'] not in a
        a[z['query']]=z['result']
    rr=records(O/'repeat_routes.jsonl')
    ts=load(O/'wild_seeds.json')['fixtures']
    stats=Counter()
    for t,r,v in zip(ts,rr,records(O/'advice_routes.jsonl'),strict=True):
        i=t['id']
        assert i==r['id']==v['id']
        stats['attempts']+=len(r['actions'])
        stats['success']+=int(r['episode']['status']=='goal')
        count=0
        for j,(x,d,z) in enumerate(zip(r['trace'],r['actions'],r['episode']['steps'],strict=True)):
            ep=dict(status='active',steps=r['episode']['steps'][:j])
            msg,m=text(t,ep);k=key(msg)
            assert x==dict(query=k,mask=m,action=d) and a[k]['action']==z['direction']==d
            verify_model(a[k],msg,tc);used.add(k)
            if m:count+=1
            if count<=1:assert z==v['episode']['steps'][j]
            new=tuple(z['position']) not in points(t,ep)
            stats['bumps']+=not z['moved']
            stats['repeats']+=not new
            if m:
                stats['notices']+=1
                stats['available']+=bool(rule(t,ep))
                stats['moved_new']+=new
                stats['without_new_exit']+=not bool(rule(t,ep))
        stats['rooms_multiple_notices']+=count>1
    assert not set(a)-previous-used
    if mode=='native':
        with server() as reset:
            for t,r in zip(ts,rr,strict=True):assert reset(t,r['actions'])==r['episode']
    d=dict(**stats,extra_calls=len(a)-len(previous),success_ids=[r['id'] for r in rr if r['episode']['status']=='goal'])
    if mode=='create':save(O/'repeat_summary.json',d)
    assert load(O/'repeat_summary.json')==d
    print('PASS repeated conditional advice',d)
if __name__=='__main__':
    mode=sys.argv[1]
    assert mode in ('freeze','run','create','verify','tokenizer','native') and __debug__
    freeze_repeat(mode=='freeze')
    if mode=='run':collect_repeat()
    elif mode!='freeze':verify_repeat(mode)
