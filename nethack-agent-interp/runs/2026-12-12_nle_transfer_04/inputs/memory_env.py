"""Pair native NLE pits at opposite walkable neighbors. G is an unused engine overlay."""
import json,random,sys
from pathlib import Path
from policy import I,O,lines,write
from maps import D,OP,point,canonical
F=8
CASES=O/'memory_cases.jsonl'
EXEC=O/'memory_runs.jsonl'
def board(j):
    rng=random.Random(420913+j)
    a,b=(('north','south'),('east','west'))[j%2]
    if (j//2)%2:a,b=b,a
    x,y=3+j%3,3+j//3
    g=[['.' if min(i,k,8-i,8-k)>0 and rng.random()<.72 else '#' for i in range(9)] for k in range(9)]
    for d,(dx,dy) in D.items():g[y+dy][x+dx]='.' if d in [a,b] else '#'
    g[y][x]='@'
    g[1][1]='G'
    return [''.join(r) for r in g],[a,b]
def pos(grid,d):
    x,y=point(grid,'@')
    a,b=D[d]
    return x+a,y+b
def native():
    from engine import Game
    class Pit(Game):
        def _display(self,raw,depth,p):
            # Record the native ^ before presenting the deliberately masked floor.
            places=[(x,y) for y,s in enumerate(raw) for x,v in enumerate(s) if v=='^']
            if tuple(p)!=self.xy:assert places==[self.xy],(places,self.xy)
            return super()._display([s.replace('^','.') for s in raw],depth,p)
    return Pit
def play(Pit,grid,seed,d):
    game=Pit(grid,seed)
    x,y=game.xy=pos(grid,d)
    game.source+=f'TRAP:"pit",({x+1},{y+1})\n'
    return game
def generate():
    assert len({canonical(board(j)[0]) for j in range(F)})==F
    pit=native()
    for j in range(F):
        grid,choices=board(j)
        for d in choices:
            seed=735900+j
            with play(pit,grid,seed,d) as game:
                trial=game.replay([d])
                assert trial==game.replay([d])
                step=trial['steps'][0]
                assert step['moved'] and 'pit' in step['message'].lower()
                yield dict(id=f'm{j:02}_{d}',family=f'm{j:02}',grid=grid,choices=choices,seed=seed,
                    pit=d,safe=OP[d],prior=trial)
def replay():
    from memory_lab import events
    cases=lines(CASES)
    ledger=lines(O/'memory_ledger.jsonl')
    actions=events(ledger)
    pit=native()
    for r in cases:
        with play(pit,r['grid'],r['seed'],r['pit']) as game:
            assert game.replay([r['pit']])==r['prior']
            for kind,d in actions[r['id']].items():
                s=game.replay([d])
                assert s['initial']==r['prior']['initial'] and s==game.replay([d])
                moved=s['steps'][0]
                assert moved['moved'] and moved['position']==list(pos(r['grid'],d))
                assert ('pit' in moved['message'].lower())==(d==r['pit'])
                yield dict(id=r['id'],kind=kind,action=d,safe=d==r['safe'],engine=s)
def produce(file,rows,new):
    rows=list(rows)
    if new:
        with file.open('x') as f:
            for r in rows:write(f,r)
    assert lines(file)==rows
    print('PASS native memory',file.name,len(rows))
if __name__=='__main__':
    mode=sys.argv[1]
    assert mode in ('cases','run','verify')
    if mode!='run':produce(CASES,generate(),mode=='cases')
    if mode!='cases':produce(EXEC,replay(),mode=='run')
