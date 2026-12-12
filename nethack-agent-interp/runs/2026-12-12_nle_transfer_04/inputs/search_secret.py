"""Exploratory, after clean-world trials began. Replace the front wall with a native
secret door and replay the same displayed cues. This measures discovery after a
scripted search expansion. No door-opening or navigation-success claim.
"""
import datetime,json,sys
from policy import O,I,lines,write,sha
from search_world import branch,ORDER,display,native_arm
LOCK=O/'search_secret_lock.json'
SCREENS=O/'search_frames.jsonl'
RAW=O/'search_secret.jsonl'
MAIN=O/'search_agent.jsonl'
RESULT=O/'search_secret_summary.json'
BUDGET=[1,3,5,10,20]
def lock(create=False):
    check={p.name:sha(p) for p in [I/'search_secret.py',I/'engine.py',I/'search_world.py',O/'search_lock.json',SCREENS]}
    if create:
        assert not RAW.exists()
        with LOCK.open('x') as f:json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         files=check,method='Exploratory native hidden-door discovery. Same visible prompts as plain wall. Compare scripted repetition budgets 1/3/5/10/20 until discovery. No door opening or utility estimate.',
         budgets=BUDGET),f,indent=2)
    assert json.loads(LOCK.read_bytes())['files']==check
def hidden():
    from engine import Game,DELTA,sha as digest
    class Hidden(Game):
        def __init__(self,w):
            super().__init__(w['grid'],w['seed'])
            dx,dy=DELTA[w['forward']]
            x,y=self.cell=(4+dx,4+dy)
            # Only replace one interior solid with S in the native lev_comp source.
            ls=self.source.splitlines()
            assert ls[3]=='MAP' and ls[y+5][x+1]=='-'
            ls[y+5]=ls[y+5][:x+1]+'S'+ls[y+5][x+2:]
            self.source='\n'.join(ls)+'\n'
        def _display(self,raw,depth,pos):
            x,y=self.cell
            if raw[y][x]!='+':return super()._display(raw,depth,pos)
            # Preserve the real + on the terminal frame. Validate the other 80 cells
            # against the unmodified maze and never step after discovery.
            g=raw.copy()
            g[y]=g[y][:x]+'-'+g[y][x+1:]
            out=super()._display(g,depth,pos)
            out[y]=out[y][:x]+'+'+out[y][x+1:]
            return out
    for w in lines(SCREENS):
        with Hidden(w) as game:
            x,y=game.cell
            for h in 'CPL':
                origin=native_arm(game,w,h)
                t=origin['steps'][-1]
                assert t['native_grid'][y][x] in '|- ' and display(t)==w['screen']
                steps=[]
                for n in range(20):
                    obs,end=game.env.step(ord('s'))
                    a=game._finish(obs,end,'s')
                    assert a['position']==[4,4] and a['moves']==t['moves']+1+n
                    steps.append(a)
                    if a['native_grid'][y][x]=='+':break
                found=steps[-1]['native_grid'][y][x]=='+'
                origin2=native_arm(game,w,h)
                assert origin==origin2
                move=game.step(w['side'] if w['n'] else w['back'])
                assert move['moved'] and move['native_grid'][y][x]!='+'
                yield dict(id=w['id'],h=h,position=[x,y],origin=origin,move=move,search=steps,
                    found=len(steps) if found else None,floor_behind=w['grid'][2*y-4][2*x-4]!='#')
def summary():
    src={w['id']:w for w in lines(SCREENS)}
    raw=lines(RAW)
    data={(r['id'],r['h']):r for r in raw}
    assert len(raw)==len(data)==72
    for (i,h),r in data.items():
        w=src[i]
        t=r['origin']
        original=w['histories'][h]
        assert display(t['steps'][-1])==w['screen']
        assert t['seed']==original['seed'] and t['source_sha256']!=original['source_sha256']
        assert [(s['action'],s['moved']) for s in t['steps']]==[(s['action'],s['moved']) for s in original['steps']]
        x,y=r['position']
        assert r['move']['moved'] and r['move']['native_grid'][y][x]!='+'
        assert len(r['search'])==(r['found'] or 20)
        for j,s in enumerate(r['search'],1):
            assert s['position']==[4,4] and s['keys'].startswith('s') and s['moves']==t['steps'][-1]['moves']+j
            assert (s['native_grid'][y][x]=='+')==(s['grid'][y][x]=='+')==(r['found']==j)
    rows={(r['id'],r['condition']):r for r in lines(MAIN)}
    assert len(rows)==264
    def group(h,a=None):
        q=[data[i,h] for i in src if a is None or rows[i,a]['action']=='search']
        return dict(trigger=len(q),n=24,discovered=[sum(bool(r['found']) and r['found']<=n for r in q) for n in BUDGET],
                    native_search_calls=[sum(min(r['found'] or 20,n) for r in q) for n in BUDGET])
    return dict(budget=BUDGET,visible_inputs_checked=72,layouts=24,
        floor_behind=sum(data[i,'C']['floor_behind'] for i in src),
        always={h:group(h) for h in 'CPL'},arms={a:group(branch(a),a) for a in ORDER if a!='I'},
        sha256={p.name:sha(p) for p in [RAW,MAIN,LOCK]})
if __name__=='__main__':
    mode=sys.argv[1]
    assert __debug__ and mode in ['freeze','generate','native','summary','verify']
    lock(mode=='freeze')
    if mode=='generate':
        with RAW.open('x') as f:
            for r in hidden():write(f,r)
    if mode=='native':
        for r,v in zip(hidden(),lines(RAW),strict=True):assert r==v
    if mode in ['summary','verify']:
        q=summary()
        if mode=='summary':
            with RESULT.open('x') as f:json.dump(q,f,indent=2)
        assert q==json.loads(RESULT.read_bytes())
        print(q['always'])
    print('PASS search hidden',mode)
