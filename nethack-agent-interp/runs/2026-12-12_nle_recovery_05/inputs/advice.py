"""Post hoc practical control after observing the null binary-label result.

Give all four directions in fixed order. Change only four symbols. Compare a
language reminder with unfilled slots to a correct mask and its complement.
The mask uses visible floors/stairs/corridors and position history, no route.
Collect first-action proposals in dsh, then re-query the policy on its actual
states after correct advice. Compare to the explicit mask baseline separately.
"""
from intervention import *
from collections import Counter
VARIANTS=('word','valid','inverted')
def rule(t,ep):
    pts=points(t,ep)
    g=view(t,ep)['screen']
    return [d for d in D if walk(g,pts[-1],d) in '.<>#' and step(pts[-1],d) not in pts]
def cue(t,ep,arm):
    good=rule(t,ep)
    fields=[d+' '+('?' if arm=='word' else str(int((d in good)==(arm=='valid')))) for d in D]
    return prompt(t,ep,'1')+'\n已经到过当前格。优先走向可走且没有到过的新格。下列各方向通往新格吗（1 是，0 否，? 未提供）？\n'+'，'.join(fields)
def setup(new):
    freeze()
    p=O/'advice_lock.json'
    h={f.name:sha(f) for f in [I/'advice.py',O/'intervene_lock.json',O/'intervene.jsonl']}
    if new:
        assert not (O/'advice.jsonl').exists()
        save(p,dict(utc=datetime.now(timezone.utc).isoformat(),files=h))
    assert load(p)['files']==h
def collect():
    model=Local()
    with Harness() as h,(O/'advice.jsonl').open('x') as log:
        for t,r in zip(load(O/'wild_seeds.json')['fixtures'],records(O/'base.jsonl'),strict=True):
            if r['trigger'] is None:continue
            ep=prefix(r);good=rule(t,ep)
            xs={a:h.proposal(cue(t,ep,a),model) for a in VARIANTS}
            write(log,dict(id=t['id'],trigger=r['trigger'],good=good,answers=xs))
            print('advice',t['id'],flush=True)
def branch():
    cache={x['query']:x['result'] for f in ('queries','patch_queries') for x in records(O/(f+'.jsonl'))}
    extra={r['id']:r['answers']['valid'] for r in records(O/'advice.jsonl')}
    with Harness() as h,server() as reset,(O/'advice_routes.jsonl').open('x') as out,(O/'advice_queries.jsonl').open('x') as log:
        model=None
        def get(q):
            nonlocal model
            k=key(q)
            if k not in cache:
                if model is None:model=Local()
                cache[k]=h.proposal(q,model)
                write(log,dict(query=k,result=cache[k]))
            return cache[k]
        for t in load(O/'wild_seeds.json')['fixtures']:
            r=play(t,'patch',get,reset,extra.get(t['id']))
            j=r['trigger']
            r['arm']='valid'
            for e in r['trace']:e['arm']='valid'
            if j is not None:
                r['trace'][j].update(flag='mask',query=key(extra[t['id']]['messages'][1]['content']))
            write(out,r)
            print('valid',r['id'],len(cache),flush=True)
def verify(mode):
    from evaluate import tokcheck,verify_model
    tc=tokcheck() if mode=='tokenizer' else None
    cache={x['query']:x['result'] for f in ('queries','patch_queries','advice_queries') for x in records(O/(f+'.jsonl'))}
    cases={x['id']:x for x in records(O/'advice.jsonl')}
    replay=records(O/'advice_routes.jsonl')
    allarms=Counter();seen=Counter();diffs=Counter();n_same=0;ties=Counter()
    for t,r,s in zip(load(O/'wild_seeds.json')['fixtures'],records(O/'base.jsonl'),replay,strict=True):
        i=t['id'];j=r['trigger']
        assert i==r['id']==s['id'] and s['trigger']==j
        if j is not None:
            u=cases[i];ep=prefix(r)
            assert u['trigger']==j and s['episode']['steps'][:j]==ep['steps'] and u['good']==rule(t,ep)
            q=u['answers']
            for a in VARIANTS:
                z=q[a]
                verify_model(z,cue(t,ep,a),tc)
                allarms[a]+=int(z['action'] in u['good'])
                seen[a]+=int(bool(u['good']))
                ties[a]+=int(list(z['logits'].values()).count(max(z['logits'].values()))>1)
                diffs[a]+=int(z['action']!=q['word']['action'])
            x,y=q['valid'],q['inverted']
            assert sum(a!=b for a,b in zip(x['input_ids'],y['input_ids'],strict=True))==4
            n_same+=int(x['action']==y['action'])
        else:assert r['episode']==s['episode']
        for k,(a,b,w) in enumerate(zip(s['actions'],s['episode']['steps'],s['trace'],strict=True)):
            ep=dict(status='active',steps=s['episode']['steps'][:k])
            msg=cue(t,ep,'valid') if k==j else prompt(t,ep)
            row=cases[i]['answers']['valid'] if k==j else cache[key(msg)]
            if k!=j:verify_model(row,msg,tc)
            assert w==dict(arm='valid',query=key(msg),proposed=a,executed=a,external=False,flag='mask' if k==j else '?')
            assert b['direction']==a==row['action']
    assert len(cases)==sum(x['trigger'] is not None for x in replay)
    if mode=='native':
        with server() as reset:
            for t,s in zip(load(O/'wild_seeds.json')['fixtures'],replay,strict=True):
                assert reset(t,s['actions'])==s['episode']
    totals=dict(n=len(cases),eligible=seen['valid'],choices=dict(allarms),ties=dict(ties),changes_vs_word=dict(diffs),
       valid_inverted_same=n_same,arrival=sum(x['episode']['status']=='goal' for x in replay),
       attempts=sum(len(x['actions']) for x in replay),success_ids=[x['id'] for x in replay if x['episode']['status']=='goal'])
    if mode=='create':save(O/'advice_summary.json',totals)
    assert load(O/'advice_summary.json')==totals
    print('PASS supplemental directional hints',totals)
if __name__=='__main__':
    mode=sys.argv[1];assert __debug__ and mode in ('freeze','collect','branch','create','verify','tokenizer','native')
    setup(mode=='freeze')
    if mode=='collect':collect()
    elif mode=='branch':branch()
    elif mode!='freeze':verify(mode)
