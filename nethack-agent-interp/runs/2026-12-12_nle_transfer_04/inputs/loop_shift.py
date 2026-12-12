"""Exploratory sensitivity after seeing partial loop outcomes. Use 16 novel paths,
always coordinates only and yes first. In even rooms the start appears again
at step 4. In odd rooms the endpoint appeared at step 2. All other matching
constraints are the same as in loop_plan.md. Run after the main archive.
"""
import sys,datetime,random
from itertools import product
from statistics import mean
from wild_design import D,O,I,step,cell,load,save,records,sha,key
import loop_task as core
LOCK=O/'loop_shift_lock.json'
OLD=core.PATHS
DOC=O/'loop_shift_summary.json'
def lock(new):
    core.lock()
    files=[I/'loop_shift.py',I/'loop_shift.sh',core.LOCK,OLD]
    hs={p.name:sha(p) for p in files}
    if new:save(LOCK,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=hs))
    assert load(LOCK)['files']==hs
def choose_pair(t,j):
    s=t['initial']
    seen={tuple(r['actions']) for r in load(OLD) if r['family']==t['id']}
    good=[]
    for a in product(D,repeat=6):
        p=[tuple(t['start'])]
        for d in a:p.append(step(p[-1],d))
        if any(cell(s['screen'],z) not in '.@' or list(z)==t['goal'] for z in p):continue
        if any(a==b for a,b in zip(p,p[2:])):continue
        if len(set(p)) in (6,7) and a not in seen:good.append((a,p))
    n=2*(j%2)
    for a,p in good:
        if p[n]!=p[n+4] or len(set(p))!=6:continue
        for b,q in good:
            if len(set(q))!=7 or sorted(a)!=sorted(b):continue
            if [i for i in range(7) if p[i]!=q[i]]==[4-n]:
                return [(list(x),list(map(list,y))) for x,y in ((a,p),(b,q))]
    raise AssertionError(t['id'])
def trials():
    cases=[(r,False,False) for r in load(core.PATHS)]
    random.Random(124008).shuffle(cases)
    return cases
def verify(with_tok):
    if with_tok:
        from wild_audit import tokenizer
        tok=tokenizer()
    frames=load(core.PATHS)
    assert len(frames)==16
    for r,(t,c) in zip(frames,core.cases(),strict=True):
        assert all(r[k]==v for k,v in c.items())
        for j,z in enumerate(r['episode']['steps']):
            assert z['position']==z['frame']['blstats'][:2]==r['positions'][j+1] and z['moved']
            assert z['direction']==r['actions'][j] and z['origin']==r['positions'][j]
            assert z['frame']['hash']==key({k:v for k,v in z['frame'].items() if k!='hash'})
    calls={}
    for r,(c,explicit,reverse) in zip(records(core.LEDGER),trials(),strict=True):
        assert c['id']==r['id'] and not r['explicit'] and not r['reverse']
        assert r['messages'][1]['content']==core.prompt(c,False) and r['truth']==c['truth']
        assert r['prefix_ids']==core.PREFIX and r['tools'][0]['function']==core.schema(False)
        assert r['agent']['actions']==[r['action']]==[min(core.TOK,key=lambda a:(-r['logits'][a],core.TOK[a]))]
        if with_tok:tok(r)
        calls[r['id']]=r
    assert len(calls)==16
    hit=lambda r:r['action']==r['truth']
    groups={}
    for side in (0,1):
        tags=[r['id'] for j,r in enumerate(load(core.SEEDS)['fixtures']) if j%2==side]
        pairs=[(calls[i+'_1'],calls[i+'_0']) for i in tags]
        groups[['start','end'][side]]=dict(correct=sum(hit(a)+hit(b) for a,b in pairs),both=sum(hit(a) and hit(b) for a,b in pairs))
    return dict(n=16,groups=groups,correct=sum(map(hit,calls.values())),ties=sum(r['logits']['yes']==r['logits']['no'] for r in calls.values()),
        both=sum(g['both'] for g in groups.values()),hashes={p.name:sha(p) for p in (LOCK,core.PATHS,core.LEDGER)})
if __name__=='__main__':
    mode=sys.argv[1]
    assert __debug__ and mode in ['freeze','create','run','verify','native','tokenizer']
    lock(mode=='freeze')
    core.PATHS=O/'loop_shift_paths.json'
    core.LEDGER=O/'loop_shift_calls.jsonl'
    core.pair=choose_pair
    core.trials=trials
    if mode in ['create','native']:core.acquire(mode=='create')
    if mode=='run':core.run()
    if mode in ['verify','run','tokenizer']:
        result=verify(mode=='tokenizer')
        if mode=='run':save(DOC,result)
        assert result==load(DOC)
        print('PASS position check',result)
