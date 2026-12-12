"""NLE two-key branch census and separate policy enactment. No model or oracle action."""
from collections import Counter
from datetime import datetime, timezone
import sys
from wild_design import I,O,D,sha,save,load,records,visible,position,step
from wild_engine import __version__,isolated,replay
from policy import write

SEEDS=O/'contrast_seeds.json'
LOCK=O/'route_lock.json'
ROUTES=O/'routes.jsonl'
POLICIES=O/'policies.jsonl'
ENACTED=O/'enacted.jsonl'

def guard(mode):
    files={p.name:sha(p) for p in [SEEDS,*(I/k for k in (
        'enact.py','wild_engine.py','wild_design.py','policy.py','config.json','routes_plan.md'))]}
    if mode=='freeze':
        assert not any(p.exists() for p in (LOCK,ROUTES,ENACTED))
        save(LOCK,dict(utc=datetime.now(timezone.utc).isoformat(),files=files,nle=__version__))
    d=load(LOCK)
    assert d['files']==files and d['nle']==__version__=='1.3.0'
    raw=load(SEEDS);ts=raw['fixtures']
    assert raw['nle']==__version__ and [t['id'] for t in ts]==[f'u{i:02d}' for i in range(24)]
    for t in ts:
        x,y=t['start']
        a,b=(t['targets'][k]['goal'] for k in ('A','B'))
        dx,dy=a[0]-x,a[1]-y
        assert dx*dx+dy*dy==4 and b==[x-dy,y+dx]
    return {t['id']:t for t in ts}

def execute(env,t,a,b):
    # The game has no goal marker. Use a sentinel outside the board throughout.
    x=replay(env,dict(t,goal=[-1,-1]),[a,b])
    one,two=x['steps']
    s=one['frame'];p=position(s)
    assert p==step(t['start'],a) and one['moved'] and one['position']==list(p)
    assert s['normal'] and not s['terminal'] and not any(s['misc']) and s['blstats'][12]==1
    for label in ('A','B'):
        target=t['targets'][label];ref=target['refs'][a]
        assert target['goal']!=list(p) and ref['positions'][0]==list(p) and ref['hashes'][0]==s['hash']
    assert x['status'] in ('active','prompt','depth','terminal')
    return s,dict(position=two['position'],status=x['status'],hash=two['frame']['hash'])

def arrived(t,label,last):
    return last['status']=='active' and last['position']==t['targets'][label]['goal']

def census(env,ts):
    rows=[];counts=Counter();statuses=Counter()
    for t in ts.values():
        for a in D:
            start=None;second={}
            for b in D:
                s,last=execute(env,t,a,b)
                if start is None:start=s
                assert start==s
                second[b]=last
                statuses[last['status']]+=1
                counts['stationary']+=last['position']==list(position(s))
                counts['returned']+=last['position']==t['start']
            g=visible(dict(goal=[-1,-1]),start)
            assert len(g)==9 and all(len(line)==9 for line in g)
            assert g[4][4]=='@' and ''.join(g).count('@')==1 and not set('ABG').intersection(''.join(g))
            offsets={}
            for label in ('A','B'):
                target=t['targets'][label]
                dx,dy=(v-u for v,u in zip(target['goal'],position(start),strict=True))
                assert 0<abs(dx)+abs(dy)<=3 and g[4+dy][4+dx]=='.'
                offsets[label]=[dx,dy]
                correct=[b for b,last in second.items() if arrived(t,label,last)]
                assert correct==([a] if a==target['axis'] else [])
                if correct:
                    assert second[a]['hash']==target['refs'][a]['hashes'][1]
                counts['successes']+=len(correct)
            assert offsets['A']!=offsets['B']
            rows.append(dict(id=t['id'],first=a,frame=start,grid=g,offsets=offsets,second=second))
    assert len(rows)==96 and counts['successes']==48 and sum(statuses.values())==384
    print('CENSUS',dict(counts),'STATUS',dict(statuses))
    return rows

def enact(env,ts):
    traces=records(ROUTES)
    index={(r['id'],r['first']):r for r in traces}
    assert len(traces)==len(index)==96
    policies=records(POLICIES)
    assert policies
    rows=[]
    for r in policies:
        tid,label,arm,a,b=(r[k] for k in ('id','goal','arm','first','second'))
        assert label in ('A','B') and a in D and b in D
        t=ts[tid];ref=index[tid,a]
        s,last=execute(env,t,a,b)
        assert s==ref['frame'] and last==ref['second'][b]
        rows.append(dict(id=tid,goal=label,arm=arm,first=a,second=b,
                         positions=[list(position(s)),last['position']],success=arrived(t,label,last),
                         hashes=[s['hash'],last['hash']]))
    print('POLICY SHA256',sha(POLICIES),'ARRIVED',sum(r['success'] for r in rows),'OF',len(rows))
    return rows

def main(mode):
    assert __debug__ and mode in ('freeze','create','verify','enact','verify_enact')
    ts=guard(mode)
    if mode=='freeze':
        print('PASS freeze',sha(LOCK))
        return
    generate=mode in ('create','enact')
    is_grid=mode in ('create','verify')
    dest=ROUTES if is_grid else ENACTED
    assert dest.exists()!=generate
    with isolated() as env:
        result=census(env,ts) if is_grid else enact(env,ts)
    if generate:
        with dest.open('x') as f:
            for row in result:write(f,row)
    assert result==records(dest)
    print('PASS',mode,len(result),dest.name,sha(dest))

if __name__=='__main__':main(sys.argv[1])
