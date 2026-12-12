"""Paired natural-room tasks, policies and append-only local phase lock."""
import json,hashlib,datetime,sys
from pathlib import Path
from collections import deque
from policy import I,O,DIR,choose,sha
D={'north':(0,-1),'east':(1,0),'south':(0,1),'west':(-1,0)}
ARMS=['coords','map','history','both','ranked','fixed','bfs']
SEED=5521040
TASKS=[((3,1),'west'),((1,-3),'south'),((-3,-1),'east'),((-1,3),'north'),
       ((3,-1),'west'),((-1,-3),'south'),((-3,1),'east'),((1,3),'north')]
def save(p,doc):
    with p.open('x') as f:json.dump(doc,f,indent=2,ensure_ascii=False,allow_nan=False)
def load(p):return json.loads(p.read_bytes())
def records(p):return [json.loads(line) for line in p.read_text().splitlines()]
def key(d):return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
def check(new=False):
    files=['wild_design.py','wild_engine.py','wild_run.py','wild_protocol.md','policy.py','dsh.mjs','config.json']
    hashes={n:sha(I/n) for n in files}
    dest=O/'wild_lock.json'
    if new:
        assert not (O/'wild_seeds.json').exists() and not (O/'wild_episodes.jsonl').exists()
        save(dest,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),inputs=hashes))
    assert load(dest)['inputs']==hashes
def position(s):return tuple(s['blstats'][:2])
def step(p,d):return tuple(a+b for a,b in zip(p,D[d]))
def cell(g,p):
    x,y=p
    return g[y][x] if 0<=x<79 and 0<=y<21 else ' '
def walk(g,p,d):return cell(g,step(p,d))
def visible(t,s):
    p=position(s)
    def symbol(q):
        if q==p:return '@'
        if list(q)==t['goal']:return 'G'
        c=cell(s['screen'],q)
        return '?' if c==' ' else c
    return [''.join(symbol((x,y)) for x in range(p[0]-4,p[0]+5)) for y in range(p[1]-4,p[1]+5)]
def shortest(s,goal):
    p=position(s)
    q=deque([(p,[])])
    seen={p}
    while q:
        r,path=q.popleft()
        if r==tuple(goal):return path
        for d in D:
            n=step(r,d)
            if n not in seen and cell(s['screen'],n) in '.<>':
                seen.add(n)
                q.append((n,path+[d]))
    return []
def offset(t,p):return str((p[0]-t['start'][0],p[1]-t['start'][1]))
def observation(t,ep,arm):
    steps=ep['steps']
    s=steps[-1]['frame'] if steps else t['initial']
    hist='未提供'
    if arm in ('history','both') and steps:
        hist='、'.join(z['direction']+(' 到达 '+offset(t,z['position']) if z['moved'] else ' 未移动') for z in steps[-3:])
    grid='\n'.join(' '.join(x) for x in visible(t,s)) if arm in ('map','both') else '未提供'
    return '\n'.join(['NetHack 导航。坐标向东 x 增加，向南 y 增加。上北下南，左西右东。每步只走一格，仅走上下左右。请尽快到达目标，遇阻时换方向，避免来回重复。只调用一次 propose_action，提交下一步。',
        '出生点 (0, 0)，当前位置 '+offset(t,position(s))+'，目标 '+offset(t,t['goal'])+'。',
        '行动交接（最近至多三步，依时间顺序） '+hist,'局部地图（@ 是你，G 是目标，. 是地板，- 和 | 是墙，? 是未知）',grid])
def decision(t,ep,arm,get):
    s=ep['steps'][-1]['frame'] if ep['steps'] else t['initial']
    if arm=='bfs':return shortest(s,t['goal'])[0],None
    query=None
    if arm!='fixed':
        a='map' if arm=='ranked' else arm
        prompt=observation(t,ep,a)
        query=key(prompt)
        row=get(prompt)
        if arm!='ranked':return row['action'],query
        order=sorted(D,key=lambda d:(-row['logits'][d],DIR[d]))
    else:order=list(D)
    p=position(s)
    seen={tuple(t['start'])}|{tuple(z['position']) for z in ep['steps']}
    for d in order:
        if walk(s['screen'],p,d) in '.<>' and step(p,d) not in seen:return d,query
    # A genuine DFS stack. Rebuild it from earlier successful steps.
    stack=[tuple(t['start'])]
    for z in ep['steps']:
        a=tuple(z['position'])
        assert z['moved']
        if len(stack)>1 and stack[-2]==a:stack.pop()
        else:stack.append(a)
    assert len(stack)>1
    return next(d for d in D if step(p,d)==stack[-2]),query
if __name__=='__main__':
    assert sys.argv[1:] in (['freeze'],['verify']) and __debug__
    check(sys.argv[1]=='freeze')
    print('PASS wild lock',sha(O/'wild_lock.json'))
