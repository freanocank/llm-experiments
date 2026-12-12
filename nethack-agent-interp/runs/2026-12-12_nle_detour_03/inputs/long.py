"""Online two-floor closed loop. Revalidate every prefix in the native engine.
An exact observation cache is valid for these deterministic memoryless proposals.
Only the two DFS wrappers retain visited squares. No automatic retry after a bump.
"""
import subprocess,os,sys,json,time,hashlib
from pathlib import Path
from maps import path,point,go,question,D,OP
from policy import lines,write,O,I,Harness,DIR,choose
from repair import Controller
from lock import check
ARMS=['raw','steer','memory','fixed','oracle']
def tasks():
    data=lines(O/'cases.jsonl')
    for j in range(8):
        def pick(i,var,d):
            [r]=[r for r in data if r['family']==f't{i:02d}' and r['variant']==var and r['goal']==d]
            return r
        a=pick(j,0,('north','east')[j%2])
        b=pick(j+8,1,('south','west')[j%2])
        yield dict(id=a['family'],top=a['id'],lower=b['id'],seed=480000+j,
                   grid=[s.replace('G','>') for s in a['grid']],
                   lower_grid=[s.replace('@','<') for s in b['grid']],budget=len(a['route'])+len(b['route'])+9)
def obs(state):
    return [s.replace('>','G').replace('<','.') for s in state['grid']]
def key(grid):
    return hashlib.sha256(question(grid).encode()).hexdigest()
def cache():
    raw={key(r['grid']):r for r in lines(O/'test.jsonl')}
    steer={key(rawrow['grid']):s for rawrow,s in zip(lines(O/'test.jsonl'),lines(O/'repair.jsonl'),strict=True)}
    assert len(raw)==len(steer)==192
    return {'raw':raw,'steer':steer}
def choose_step(state,arm,lookup,visited,stack):
    g=obs(state)
    p=point(g,'@')
    if not any('G' in r for r in g):
        assert state['depth']==1
        visited.clear()
        stack.clear()
        return 'down',None
    if arm=='oracle':return path(g)[0],None
    k=None
    if arm!='fixed':
        k=key(g)
        rec=lookup('raw' if arm=='memory' else arm,g)
        if arm in ('raw','steer'):return rec['action'],k
    rank=list(D) if arm=='fixed' else sorted(D,key=lambda a:(-rec['logits'][a],DIR[a]))
    visited.add(p)
    for a in rank:
        new=go(g,p,a)
        if new not in visited:
            stack.append(a)
            return a,k
    return OP[stack.pop()],k
class Engine:
    def __enter__(self):
        py=os.environ.get('NLE_PY',str(Path.home()/'.codex/skills/nethack_agent_player/.venv/bin/python'))
        self.p=subprocess.Popen([py,'-B',str(I/'engine.py'),'serve'],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        return self
    def __exit__(self,*a):
        self.p.stdin.close()
        assert self.p.wait(timeout=15)==0
    def get(self,t,actions):
        write(self.p.stdin,dict(**t,actions=actions))
        state=json.loads(self.p.stdout.readline())
        assert 'error' not in state,state
        assert len(state['steps'])==len(actions)
        return state
def simulate(t,arm,lookup,engine,saved=None):
    actions=[]
    stack=[]
    visited=set()
    keys=[]
    state=engine.get(t,actions) if engine else saved['episode']
    while len(actions)<t['budget']:
        frame=state['steps'][len(actions)-1] if actions else state['initial']
        if frame['done']:break
        step,k=choose_step(frame,arm,lookup,visited,stack)
        keys.append(k)
        actions.append(step)
        if engine:
            prev=state
            state=engine.get(t,actions)
            assert prev['steps']==state['steps'][:-1] and prev['initial']==state['initial']
    assert actions==[r['action'] for r in state['steps']]
    assert state['success']==state['steps'][-1]['done']
    if arm=='oracle':assert state['success'] and len(actions)==t['budget']-8
    allframes=[state['initial']]+state['steps']
    unique=len({(r['depth'],*r['position']) for r in allframes})
    return dict(task=t,arm=arm,actions=actions,queries=keys,episode=state,
                down=state['depth']==2,success=state['success'],repeated=len(allframes)-unique,
                bumps=sum(not r['moved'] for r in state['steps']))
def run():
    check('long')
    c=cache()
    clock=time.monotonic()
    with Engine() as engine,Controller() as model,Harness() as h,(O/'long_decisions.jsonl').open('x') as log,(O/'long.jsonl').open('x') as f:
        def lookup(arm,g):
            k=key(g)
            if k not in c[arm]:
                if arm=='raw':
                    model.mode='base'
                    model.state={}
                    model.saved={}
                    model.pos=-1
                    rec=h.proposal(question(g),model.local)
                else:rec=model.decide(h,question(g))
                write(log,dict(query=k,grid=g,arm=arm,result=rec))
                c[arm][k]=rec
            return c[arm][k]
        for t in tasks():
            for a in ARMS:
                result=simulate(t,a,lookup,engine)
                write(f,result)
                print(t['id'],a,result['down'],result['success'],len(result['actions']),round(time.monotonic()-clock,2),flush=True)
def verify(native=False):
    check('long')
    c=cache()
    extra=set()
    seen=set()
    for r in lines(O/'long_decisions.jsonl'):
        a,k=r['arm'],r['query']
        g=r['grid']
        assert key(g)==k and k not in c[a]
        rec=r['result']
        raw=rec if a=='raw' else rec['raw']
        assert raw['messages'][1]['content']==question(g)
        assert choose(raw['logits'])==raw['action']
        if a=='steer':
            pred=choose(rec['scores'])
            assert pred==rec['pred'] and rec['action']==choose(rec['shifts'][pred]['logits'])
        assert rec['agent']['actions']==[rec['action']]
        c[a][k]=rec
        extra.add((a,k))
    def lookup(a,g):
        k=key(g)
        seen.add((a,k))
        return c[a][k]
    rows=lines(O/'long.jsonl')
    specs=[(t,a) for t in tasks() for a in ARMS]
    for (t,a),r in zip(specs,rows,strict=True):
        assert simulate(t,a,lookup,None,r)==r
    assert extra<=seen
    if native:
        with Engine() as e:
            for r in rows:assert r['episode']==e.get(r['task'],r['actions'])
    print('PASS two floors',len(rows),'episodes',len(extra),'new proposals',len(seen),'unique queries, native',native)
if __name__=='__main__':
    assert sys.argv[1:] in (['run'],['verify'],['native'])
    if sys.argv[1]=='run':run()
    verify(sys.argv[1]!='verify')
