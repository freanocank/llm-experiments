"""One local dsh decision at a time. Start at birth and replay only the agent's actual prefix."""
from wild_run import *
from policy import choose
from datetime import datetime,timezone
AGENTS=['true','false','wall','fresh','fixed','bfs','greedy']
def lock(new=False):
    check()
    files=[I/'arena.py',I/'localize.py',O/'wild_lock.json',O/'wild_seeds.json']
    hashes={p.name:sha(p) for p in files}
    dest=O/'arena_lock.json'
    if new:
        assert not (O/'base.jsonl').exists()
        save(dest,dict(utc=datetime.now(timezone.utc).isoformat(),files=hashes))
    assert load(dest)['files']==hashes
def view(t,ep):
    return ep['steps'][-1]['frame'] if ep['steps'] else t['initial']
def points(t,ep):return [tuple(t['start'])]+[tuple(z['position']) for z in ep['steps']]
def trigger(t,ep):
    pts=points(t,ep)
    return next((j for j,p in enumerate(pts) if p in pts[:j] and (j<len(pts)-1 or ep['status']=='active')),None)
def prompt(t,ep,flag='?'):
    s=view(t,ep)
    return '\n'.join(['NetHack 导航。上北下南，左西右东，向东 x 增加，向南 y 增加。请尽快到达目标，避开墙壁，尽量不要重复走过旧格。仅上下左右移动一格。只调用一次 propose_action，提交下一步。',
        '历史坐标（起点到当前） '+' '.join(offset(t,p) for p in points(t,ep)),
        '目标 '+offset(t,t['goal'])+'。当前坐标此前是否出现（1 是，0 否，? 未提供） '+flag,
        '局部地图（@ 是你，G 是目标，. 是地板，- 和 | 是墙，? 是未知）',
        *[' '.join(row) for row in visible(t,s)]])
def legal(t,ep):
    s=view(t,ep)
    p=position(s)
    return [d for d in D if walk(s['screen'],p,d) in '.<>']
def fresh(t,ep):
    pts=points(t,ep)
    return [d for d in legal(t,ep) if step(pts[-1],d) not in pts]
def action(t,ep,arm,get,patched=None):
    s=view(t,ep);p=position(s)
    j=len(ep['steps'])
    info=dict(arm=arm,flag='?',query=None,proposed=None,external=False)
    if arm=='greedy':
        x,y=[a-b for a,b in zip(t['goal'],p)]
        d=('east' if x>0 else 'west') if abs(x)>=abs(y) else ('south' if y>0 else 'north')
    elif arm=='bfs':
        d=shortest(s,t['goal'])[0]
    else:
        order=list(D)
        if arm!='fixed':
            flag='?'
            if trigger(t,ep)==j:
                flag={'true':'1','false':'0','patch':'0'}.get(arm,'?')
            q=prompt(t,ep,flag)
            row=get(q)
            if arm=='patch' and flag=='0':
                row=patched
            info.update(query=key(q),flag=flag,proposed=row['action'])
            order=sorted(D,key=lambda d:(-row['logits'][d],DIR[d]))
            assert order[0]==row['action']
        d=order[0]
        if arm in ['wall','fresh','fixed']:
            ok=(legal if arm=='wall' else fresh)(t,ep)
            if ok:d=next(a for a in order if a in ok)
            elif arm!='wall':
                stack=[]
                for pos in points(t,ep):
                    if len(stack)>1 and stack[-2]==pos:stack.pop()
                    else:stack.append(pos)
                if len(stack)>1:d=next(a for a in D if step(p,a)==stack[-2])
        info['external']=info['proposed'] is not None and info['proposed']!=d
    return dict(**info,executed=d)
def play(t,arm,get,reset,patched=None):
    acts=[];trace=[]
    ep=reset(t,acts)
    while ep['status']=='active':
        dec=action(t,ep,arm,get,patched)
        acts.append(dec['executed']);trace.append(dec)
        z=reset(t,acts)
        assert z['steps'][:-1]==ep['steps']
        ep=z
    return dict(id=t['id'],arm=arm,actions=acts,episode=ep,trace=trace,trigger=trigger(t,ep))
def run():
    t0=time.monotonic()
    ts=load(O/'wild_seeds.json')['fixtures']
    assert len(ts)==32
    model=Local()
    cache={}
    with Harness() as h,server() as reset,(O/'queries.jsonl').open('x') as log:
        def get(prompt):
            k=key(prompt)
            if k not in cache:
                r=h.proposal(prompt,model)
                assert r['agent']['actions']==[r['action']]
                cache[k]=r
                write(log,dict(query=k,result=r))
            return cache[k]
        for name,arms in [('base',['base']),('routes',AGENTS)]:
            with (O/(name+'.jsonl')).open('x') as f:
                for t in ts:
                    for arm in arms:write(f,play(t,arm,get,reset))
                    print(name,t['id'],len(cache),round(time.monotonic()-t0,1),flush=True)
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['freeze'],['run'])
    lock(sys.argv[1]=='freeze')
    if sys.argv[1]=='run':run()
