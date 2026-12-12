"""Native NLE decision frames, histories and one-key branching."""
import sys,json,random
from policy import O,lines,write
from maps import rot,canonical,point
DIR=['north','east','south','west']
ORDER='ABCDPLGHRIJ'
def grids():
    rng=random.Random(8121204)
    seen=set()
    for j in range(12):
        k=j%4
        side=1 if j//4%2==0 else -1
        for _ in range(1000):
            g=[['.' if 1<=x<=7 and 1<=y<=7 and rng.random()<.39 else '#' for x in range(9)] for y in range(9)]
            g[7][4]='@'
            g[1][2]='G'
            g[3][4]=g[4][3]=g[4][5]='#'
            for y in (4,5,6):g[y][4]='.'
            for y in (5,6,7):
                for x in [3,5]:g[y][x]='#'
            g[4][4+side*2]='.'
            g[3][4+side*2]='.'
            def render():
                p=[''.join(r) for r in g]
                for _ in range(k):p=rot(p)
                return p
            a=render()
            g[4][4+side]='.'
            b=render()
            ks={canonical(t) for t in (a,b)}
            if len(ks)==2 and not seen&ks:
                seen|=ks
                for n,grid in enumerate([a,b]):
                    yield dict(id=f's{j:02d}_{n}',family=f's{j:02d}',n=n,seed=813040+j,
                        grid=grid,forward=DIR[k],back=DIR[(k+2)%4],side=DIR[(k+side)%4])
                break
        else:raise AssertionError
def prefix(r,arm):
    f,b=r['forward'],r['back']
    return [f]*3+({'C':[f]*3,'L':[b,f],'P':[]}[arm])
def branch(arm):
    return {'L':'L','P':'P','J':'P'}.get(arm,'C')
def display(frame):
    return [s.replace('G','.') for s in frame['grid']]
def native_arm(game,r,h):
    result=game.replay(prefix(r,h))
    last=result['steps'][-1]
    assert last['position']==[4,4] and not last['done']
    assert [s['moved'] for s in result['steps'][-3:]]==[h!='C']*3
    return result
def frames():
    from engine import Game
    for r in grids():
        with Game(r['grid'],r['seed']) as game:
            histories={h:native_arm(game,r,h) for h in 'CPL'}
            grid=display(histories['C']['steps'][-1])
            assert all(display(t['steps'][-1])==grid for t in histories.values())
            yield dict(**r,screen=grid,histories=histories)
def execute():
    from engine import Game
    dec={(r['id'],r['condition']):r for r in lines(O/'search_agent.jsonl')}
    assert len(dec)==24*len(ORDER)
    for w in lines(O/'search_frames.jsonl'):
        with Game(w['grid'],w['seed']) as game:
            for arm in ORDER:
                if arm=='I':continue
                h=branch(arm)
                pick=dec[w['id'],arm]['action']
                prior=native_arm(game,w,h)
                assert prior==w['histories'][h]
                old=game.current
                assert pick in ['search','move']
                if pick=='search':
                    obs,end=game.env.step(ord('s'))
                    a=game._finish(obs,end,'s')
                    assert a['position']==old['position'] and a['moves']>old['moves']
                else:
                    a=game.step(w['side'] if w['n'] else w['back'])
                    assert a['moved'] and a['moves']>old['moves']
                yield dict(id=w['id'],condition=arm,action=pick,from_hash=old['hash'],after=a)
def persist(name,fn,verify=False):
    dest=O/f'search_{name}.jsonl'
    if verify:
        for x,y in zip(fn(),lines(dest),strict=True):assert x==y
    else:
        with dest.open('x') as f:
            for row in fn():write(f,row)
    print('PASS',name,len(lines(dest)),flush=True)
if __name__=='__main__':
    assert sys.argv[1:] in (['frames'],['execute'],['verify'])
    if sys.argv[1]!='execute':persist('frames',frames,sys.argv[1]=='verify')
    if sys.argv[1]!='frames':persist('executed',execute,sys.argv[1]=='verify')
