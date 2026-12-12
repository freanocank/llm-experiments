"""First decision by condition. Every subsequent move gets the same task and its own history and remaining budget."""
from decision import *
from contextlib import ExitStack
from collections import defaultdict
COUNT=32
BRANCHES=['numeric','hidden','plain','oracle']
F=O/'follow_routes.jsonl'
Q=O/'follow_calls.jsonl'
P=O/'follow_lock.json'
def first32():
    with RAW.open() as f:
        rows=[json.loads(next(f)) for _ in range(COUNT)]
    for t,r in zip(fixtures()[:COUNT],rows,strict=True):verify_one(t,r)
    return rows
def seal(new=False):
    lock()
    h={x.name:sha(x) for x in [LOCK,I/'continuation.py']}
    h['first32']=key(first32())
    if new:
        assert not Q.exists() and not F.exists()
        save(P,dict(utc=datetime.now(timezone.utc).isoformat(),files=h))
    assert load(P)['files']==h
def after(t,steps,left):
    s=steps[-1]['frame']
    history=[t['start']]+[x['position'] for x in steps]
    return '\n'.join(['NetHack 导航。上北下南，左西右东，向东 x 增加，向南 y 增加。只能上下左右移动一格，每次按键都消耗一步。',
        '请在剩余步数内尽快到达目标，可走回旧格。仅调用一次 propose_action，提交下一步。',
        '历史坐标（起点到当前） '+' '.join(offset(t,p) for p in history),
        '当前位置 '+offset(t,history[-1])+'。目标 '+offset(t,t['goal'])+'。',
        '局部地图（@ 是你，G 是目标，. 是地板，- 和 | 是墙，? 是未知）',grid(t,s),
        '剩余步数（含本步） '+str(left)])
def episode(t,level,a,get,reset):
    n=budget(t,level)
    acts=[a];ep=reset(t,t['prefix']+acts);keys=[]
    assert [z['frame']['hash'] for z in ep['steps']]==t['reference'][a]['hashes'][:3]
    while len(acts)<n and ep['status']=='active':
        q=after(t,ep['steps'],n-len(acts))
        z=get(q)
        keys.append(key(q));acts.append(z['action'])
        before=ep
        ep=reset(t,t['prefix']+acts)
        assert ep['steps'][:-1]==before['steps']
    return dict(id=t['id'],level=level,budget=n,actions=acts,queries=keys,
                end='budget' if ep['status']=='active' else ep['status'],episode=ep)
def checkrow(t,level,a,row,calls,seen):
    n=budget(t,level);acts=row['actions'];ep=row['episode'];steps=ep['steps']
    assert row['id']==t['id']==ep['id'] and row['level']==level and t['seed']==ep['seed']
    assert acts[0]==a and row['budget']==n and 1<=len(acts)<=n
    assert [z['direction'] for z in steps]==t['prefix']+acts
    assert [z['frame']['hash'] for z in steps[:3]]==t['reference'][a]['hashes'][:3]
    assert row['end']==('budget' if ep['status']=='active' else ep['status'])
    if row['end']=='budget':assert len(acts)==n
    last=t['start']
    for j,s in enumerate(steps):
        fr=s['frame']
        assert key({k:v for k,v in fr.items() if k!='hash'})==fr['hash']
        assert s['origin']==last and s['position']==list(position(fr))
        last=s['position']
        if j<len(steps)-1:assert last!=t['goal']
    assert (last==t['goal'])==(row['end']=='goal')
    if row['end']=='goal':assert len(t['reference'][a]['path'])<=n
    for j,(k,b) in enumerate(zip(row['queries'],acts[1:],strict=True),1):
        q=after(t,steps[:2+j],n-j)
        assert k==key(q) and calls[k]['action']==b
        validate(q,calls[k]);seen.add(k)
def name(level,branch):
    return level if branch=='numeric' else 'hidden' if branch=='hidden' else branch+'_'+level
def pairs(t,r):
    for level in ['tight','slack']:
        for branch in BRANCHES:
            yield level,branch,r['answers'][name(level,branch)]['action']
def run():
    seal()
    cache={r['key']:r['answer'] for r in lines(Q)} if Q.exists() else {}
    done=lines(F) if F.exists() else []
    with Harness() as agent,server() as reset,F.open('a') as out,Q.open('a') as data:
        m=Local()
        def get(q):
            k=key(q)
            if k not in cache:
                cache[k]=agent.proposal(q,m)
                validate(q,cache[k]);write(data,dict(key=k,answer=cache[k]))
            return cache[k]
        j=0
        for t,r in zip(fixtures()[:COUNT],first32(),strict=True):
            for level,branch,a in pairs(t,r):
                row=dict(branch=branch,**episode(t,level,a,get,reset))
                if j<len(done):assert done[j]==row
                else:write(out,row)
                j+=1
            print('follow',t['id'],j,len(cache),flush=True)
def verify_follow(mode):
    seal()
    calls={r['key']:r['answer'] for r in lines(Q)}
    rows=lines(F);assert len(rows)==256 and len(calls)==len(lines(Q))
    raw=first32()
    seen=set();j=0;result={};paths={}
    with ExitStack() as ctx:
        if mode=='native':reset=ctx.enter_context(server())
        for t,r in zip(fixtures()[:COUNT],raw,strict=True):
            for level,branch,a in pairs(t,r):
                row=rows[j];j+=1
                assert row['branch']==branch
                checkrow(t,level,a,row,calls,seen)
                if mode=='native':assert reset(t,t['prefix']+row['actions'])==row['episode']
                kb=(t['id'],level,a)
                path=(row['actions'],row['queries'],row['end'])
                assert paths.setdefault(kb,path)==path
                b=result.setdefault(level+'_'+branch,dict(n=0,priority=0,possible=0,arrivals=0,keys=0,bumps=0,ids=[],other_stops=[]))
                b['n']+=1;b['keys']+=len(row['actions'])
                b['priority']+=int((a==t['axis'])==(level=='tight'))
                b['possible']+=int(len(t['reference'][a]['path'])<=row['budget'])
                b['bumps']+=sum(not z['moved'] for z in row['episode']['steps'][2:])
                if row['end']=='goal':
                    b['arrivals']+=1;b['ids'].append(t['id'])
                elif row['end']!='budget':b['other_stops'].append(t['id'])
    assert seen==set(calls)
    doc=dict(conditions=result,unique_queries=len(calls),unique_branches=len(paths),keys=sum(x['keys'] for x in result.values()))
    dest=O/'follow_summary.json'
    if mode=='create':save(dest,doc)
    assert load(dest)==doc
    print('PASS follow',mode,len(rows),len(calls),len(paths),doc['keys'])
if __name__=='__main__':
    assert __debug__
    mode=sys.argv[1]
    assert mode in ['freeze','run','create','verify','native']
    if mode=='freeze':seal(True)
    elif mode=='run':run()
    else:verify_follow(mode)
