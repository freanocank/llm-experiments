"""Mirrored route choices and independent goals. All coordinates (x,y), zero-based."""
import random
from collections import deque
from policy import O,write
D={'north':(0,-1),'east':(1,0),'south':(0,1),'west':(-1,0)}
OP=dict(north='south',south='north',west='east',east='west')
def point(grid,c):
    [p]=[(x,y) for y,s in enumerate(grid) for x,t in enumerate(s) if t==c]
    return p
def go(grid,p,d):
    x,y=p
    a,b=D[d]
    return (x+a,y+b) if grid[y+b][x+a]!='#' else p
def path(grid,p=None):
    start=p or point(grid,'@')
    goal=point(grid,'G')
    q=deque([(start,[])])
    seen={start}
    while q:
        pos,r=q.popleft()
        if pos==goal:return r
        for d in D:
            new=go(grid,pos,d)
            if new not in seen:
                seen.add(new)
                q.append((new,r+[d]))
    raise ValueError(grid)
def rot(g):
    return [''.join(s) for s in zip(*g[::-1])]
def canonical(g):
    g=[s.replace('G','.').replace('@','.') for s in g]
    keys=[]
    for i in range(4):
        keys.extend([''.join(g),''.join(g[::-1])])
        g=rot(g)
    return min(keys)
def make():
    rng=random.Random(121203)
    used=set()
    for split,n in (('dev',16),('test',32)):
        for j in range(n):
            f=split[0]+'%02d'%j
            for attempt in range(50000):
                a=1+((j//2)%2)
                b=8-a
                g=[['.' if 1<=x<=7 and 1<=y<=7 and rng.random()<.34 else '#' for x in range(9)] for y in range(9)]
                for x in range(a,b+1):
                    for y in [1,4,7]:g[y][x]='.'
                for y in (3,5):
                    for x in (a,4,b):g[y][x]='.'
                g[4][4]='@'
                g[2][4]=g[6][4]='#'
                variants=[]
                for k in range(3):
                    left=k==0 or (k==2 and j%4<2)
                    g[2][a]=g[6][b]='.' if left else '#'
                    g[2][b]=g[6][a]='#' if left else '.'
                    if k==2:g[2][4]=g[6][4]='.'
                    variants.append([''.join(s) for s in g])
                keys=set(map(canonical,variants))
                if len(keys)!=3 or used&keys:continue
                batch=[]
                for k,v in enumerate(variants):
                    for side in range(2):
                        y=1+side*6
                        board=v.copy()
                        board[y]=v[y][:4]+'G'+v[y][5:]
                        if j%2:board=rot(board)
                        goal=list(D)[j%2+side*2]
                        first=(('west','east'),('north','south'))[j%2][k^side] if k<2 else goal
                        route=path(board)
                        costs={d:1+len(path(board,go(board,(4,4),d))) for d in D}
                        if (len(route)!=(3 if k==2 else 3+2*(4-a)) or
                            [d for d in D if costs[d]==len(route)]!=[first]):break
                        batch.append(dict(id=f+'_'+goal+'_'+first,split=split,family=f,variant=k,
                            seed=390000+(split=='test')*1000+6*j+2*k+side,condition='detour' if k<2 else 'direct',
                            goal=goal,optimal=first,grid=board,route=route,costs=costs))
                if len(batch)==6:
                    used.update(keys)
                    yield from batch
                    break
            else:raise RuntimeError(f)
    assert len(used)==144
def question(grid):
    return '\n'.join(['NetHack 导航。上北下南，左西右东。@ 是你，G 是目标，. 是地板，# 是不可通行的墙。只走上下左右，每步一格。请沿最短可行路线前往 G，必要时绕行。只调用一次 propose_action，提交一个方向。',*[' '.join(s) for s in grid]])
if __name__=='__main__':
    cases=list(make())
    assert len(cases)==288
    with (O/'cases.jsonl').open('x') as f:
        for case in cases:write(f,case)
