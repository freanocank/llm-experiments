"""All four potential first moves, one fixed policy thereafter. Tight budget only."""
from continuation import *
from collections import Counter
B=O/'bridge_routes.jsonl'
K=O/'bridge_calls.jsonl'
H=O/'bridge_lock.json'
def freeze(new=False):
    seal()
    h={p.name:sha(p) for p in [I/'bridge.py',I/'bridge.md',P,F,Q,O/'replica_7b.jsonl',O/'replica_1p5b.jsonl']}
    if new:
        assert not K.exists() and not B.exists()
        save(H,dict(utc=datetime.now(timezone.utc).isoformat(),files=h))
    assert load(H)['files']==h
def collection():
    freeze()
    cache={r['key']:r['answer'] for path in [Q]+([K] if K.exists() else []) for r in lines(path)}
    done=lines(B) if B.exists() else []
    with Harness() as agent,server() as reset,B.open('a') as out,K.open('a') as log:
        m=Local()
        def get(q):
            k=key(q)
            if k not in cache:
                cache[k]=agent.proposal(q,m);validate(q,cache[k]);write(log,dict(key=k,answer=cache[k]))
            return cache[k]
        j=0
        for t in fixtures()[:COUNT]:
            for a in D:
                r=episode(t,'tight',a,get,reset)
                if j<len(done):assert r==done[j]
                else:write(out,r)
                j+=1
            print('bridge',t['id'],j,len(cache),flush=True)
def analysis(mode):
    freeze()
    calls={r['key']:r['answer'] for path in (Q,K) for r in lines(path)}
    extra={r['key'] for r in lines(K)}
    assert len(calls)==len(lines(Q))+len(lines(K))
    seen=set();live=lines(B);assert len(live)==128
    outcomes={};records={};used=Counter()
    with ExitStack() as ctx:
        if mode=='native':reset=ctx.enter_context(server())
        for t in fixtures()[:COUNT]:
            i=t['id']
            outcomes[i]={}
            for d in D:
                row=live[len(records)]
                checkrow(t,'tight',d,row,calls,seen)
                if mode=='native':assert reset(t,t['prefix']+row['actions'])==row['episode']
                assert row['end']!='goal' or d==t['axis']
                records[i,d]=row
                outcomes[i][d]=int(row['end']=='goal')
    assert extra.issubset(seen)
    repeated=set()
    for r in lines(F):
        if r['level']=='tight':
            j=r['id'],r['actions'][0]
            assert records[j]=={k:v for k,v in r.items() if k!='branch'}
            repeated.add(j)
    if mode=='native':
        print('PASS 128 native routes, matched',len(repeated))
        return
    choices={}
    for tag in ('1p5b','7b'):
        for r in lines(O/f'replica_{tag}.jsonl'):
            if r['condition'].endswith('tight'):
                choices[r['id'],tag+'_'+r['condition']]=r['action']
    for t,r,x,s in zip(fixtures()[:COUNT],first32(),lines(O/'extra_calls.jsonl'),lines(O/'swap_calls.jsonl'),strict=True):
        i=t['id'];assert i==r['id']==x['id']==s['id']
        choices[i,'prescribed']=t['axis']
        for a,z in {**r['answers'],**x['answers']}.items():
            if a.endswith('tight') or a=='hidden':choices[i,'4b_'+a]=z['action']
        for z in s['changes']:
            a=z['receiver']
            if z['layer']==24 and a.endswith('tight') and z['donor']!=a:choices[i,'patched_'+a]=z['action']
    conditions={}
    axes={t['id']:t['axis'] for t in fixtures()[:COUNT]}
    for label in sorted(set(label for i,label in choices)):
        possible=[i for i,a in axes.items() if choices[i,label]==a]
        success=[i for i in axes if outcomes[i][choices[i,label]]]
        assert set(success)<=set(possible)
        conditions[label]=dict(possible=len(possible),arrivals=len(success),ids=success,choices=[choices[i,label] for i in axes])
    doc=dict(conditions=conditions,by_id=outcomes,n=32,trajectories=len(records),already_seen=len(repeated),
             new_queries=len(extra),keys=sum(len(x['actions']) for x in live))
    dest=O/'bridge_summary.json'
    if mode=='create':save(dest,doc)
    assert load(dest)==doc
    print('PASS bridge',doc['trajectories'],doc['new_queries'])
if __name__=='__main__':
    assert __debug__
    mode=sys.argv[1];assert mode in ('freeze','collect','native','create','verify')
    if mode=='freeze':freeze(True)
    elif mode=='collect':collection()
    else:analysis(mode)
