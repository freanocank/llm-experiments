"""Post-hoc input-only controls, no model calls. python3 -B inputs/interaction.py create|verify"""
from collections import deque
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

RUN=Path(__file__).resolve().parents[1]
OUT=RUN/'outputs'
TOK=json.loads((RUN/'inputs/config.json').read_bytes())['direction_ids']
D=tuple(sorted(TOK,key=TOK.get))
V=dict(north=(0,-1),south=(0,1),west=(-1,0),east=(1,0))
OP=dict(north='south',south='north',west='east',east='west')
EPS=1e-10

def lines(name):
    return [json.loads(s) for s in (OUT/name).read_text().splitlines()]

def pos(grid,c):
    [p]=[(x,y) for y,line in enumerate(grid) for x,b in enumerate(line) if b==c]
    return p

def step(p,d):
    return tuple(x+y for x,y in zip(p,V[d]))

def clear(g,p):
    x,y=p
    return 0<=x<9 and 0<=y<9 and g[y][x]!='#'

def goal(g):
    x,y=pos(g,'@')
    u,v=pos(g,'G')
    [d]=[d for d,(dx,dy) in V.items() if (u-x,v-y)==(3*dx,3*dy)]
    return d

def bfs(g):
    # Reverse BFS certifies uniqueness of the optimal first action.
    start=pos(g,'@')
    end=pos(g,'G')
    dist={end:0}
    queue=deque([end])
    while queue:
        a=queue.popleft()
        for d in D:
            b=step(a,d)
            if clear(g,b) and b not in dist:
                dist[b]=dist[a]+1
                queue.append(b)
    [answer]=[d for d in D if dist.get(step(start,d))==dist[start]-1]
    return answer,dist[start]

def template(g):
    # Four hand-specified templates. Do not use family number, metadata,
    # search results or learned weights. Return no prediction when none fits.
    f=goal(g)
    options=[]
    for lateral in D:
        if lateral in (f,OP[f]):continue
        for k in (2,3):
            p=pos(g,'@')
            for move in [lateral]*k+[f]*3+[OP[lateral]]*k:
                p=step(p,move)
                if not clear(g,p):break
            else:
                assert p==pos(g,'G')
                options.append((k,TOK[lateral],lateral))
    return min(options)[2] if options else None

def features(grid,kind):
    flat=''.join(grid)
    cells=np.eye(4)[['.@#G'.index(c) for c in flat]].ravel()
    if kind=='cells':return cells
    h=np.eye(4)[D.index(goal(grid))]
    x=cells if kind=='goal_x_cells' else np.array([int(c=='#') for c in flat])
    return np.outer(h,x).ravel()

def fit(train,kind):
    x=np.stack([features(r['grid'],kind) for r in train])
    y=np.eye(4)[[D.index(r['optimal']) for r in train]]
    assert np.all(y.mean(0)==.25)
    mu=x.mean(0)
    z=x-mu
    gram=z@z.T
    reg=float(np.trace(gram)/len(x))
    w=z.T@np.linalg.solve(gram+reg*np.eye(len(x)),y-y.mean(0))
    def read(g):
        v=(features(g,kind)-mu)@w+y.mean(0)
        top=np.flatnonzero(v>=v.max()-EPS)
        return dict(pred=D[top[0]],tied=len(top)>1,scores=dict(zip(D,v.tolist())))
    return read,dict(width=x.shape[1],train_lambda=reg)

def main():
    train=sorted([r for r in lines('dev.jsonl') if r['condition']=='detour'],key=lambda r:r['id'])
    test=sorted([r for r in lines('test.jsonl') if r['condition']=='detour'],key=lambda r:r['id'])
    extra={r['id']:r for r in lines('gates.jsonl')}
    assert len(train)==64 and len(test)==len(extra)==128
    assert {r['family'] for r in train}=={f'd{j:02d}' for j in range(16)}
    assert {r['family'] for r in test}=={f't{j:02d}' for j in range(32)}
    assert set(extra)=={r['id'] for r in test}
    for row in train+test:
        assert goal(row['grid'])==row['goal']
        assert bfs(row['grid'])[0]==row['optimal']
    fitted={k:fit(train,k) for k in ['cells','goal_x_walls','goal_x_cells']}
    data={}
    blocks={'test':{},'gates':{}}
    for row in test:
        i=row['id']
        g=row['grid']
        fresh=extra[i]['grid']
        assert goal(fresh)==row['goal']
        changes=[(x,y) for y in range(9) for x in range(9) if g[y][x]!=fresh[y][x]]
        dx,dy=V[goal(g)]
        assert len(changes)==2 and all((x-4)*dx+(y-4)*dy<0 for x,y in changes)
        data[i]=dict(family=row['family'],goal=row['goal'],optimal=row['optimal'])
        for name,grid in [('test',g),('gates',fresh)]:
            entry={k:read(grid) for k,(read,_) in fitted.items()}
            entry['template']=dict(pred=template(grid))
            opt,cost=bfs(grid)
            assert (opt,cost)==(row['optimal'],len(row['route']))
            entry['bfs']=dict(pred=opt,distance=cost)
            blocks[name][i]=entry
    # Import reference predictions only after all input-only fits and decisions.
    reference=json.loads((OUT/'gates_summary.json').read_bytes())['probe']
    for i in data:
        for name,field in [('test','old_pred'),('gates','new_pred')]:
            blocks[name][i]['L24_reference']=dict(pred=reference[field][i])
    result={}
    for kind in [*fitted,'template','bfs','L24_reference']:
        def pred(block,i):return blocks[block][i][kind]['pred']
        def hits(block,i):return pred(block,i)==data[i]['optimal']
        report={}
        for b in blocks:
            groups={}
            for i,r in data.items():groups.setdefault((r['family'],r['goal']),[]).append(i)
            assert len(groups)==64 and all(len(x)==2 for x in groups.values())
            report[b]=dict(n=128,correct=sum(hits(b,i) for i in data),
                        both_correct=sum(all(hits(b,i) for i in ids) for ids in groups.values()),
                        changed_pairs=sum(pred(b,a)!=pred(b,c) for a,c in groups.values()),
                        ties=sum(blocks[b][i][kind].get('tied',False) for i in data),
                        abstentions=sum(pred(b,i) is None for i in data),
                        same_as_reference=sum(pred(b,i)==blocks[b][i]['L24_reference']['pred'] for i in data),
                        per_family={f:sum(hits(b,i) for i,r in data.items() if r['family']==f)
                                    for f in sorted({r['family'] for r in data.values()})})
        report['irrelevant_flip']=sum(pred('test',i)!=pred('gates',i) for i in data)
        report['stable_correct']=sum(hits('test',i) and hits('gates',i) for i in data)
        result[kind]=report
    files=[OUT/n for n in ('dev.jsonl','test.jsonl','gates.jsonl','gates_summary.json')]+[Path(__file__),RUN/'inputs/config.json']
    return dict(scope='Exploratory, added after seeing L24 outcomes. Input-only diagnostics on 64 development detours, 128 original and 128 paired far-gate detours. Direct cases excluded. No test tuning.',
        method='Training-only centered multiclass ridge with intercept, lambda = mean centered training Gram diagonal. Four cell types (. @ # G). Goal interactions tensor a supplied four-way relative goal indicator, computed from G and @, with wall bits or all cell indicators. This explicitly supplies a geometric inductive bias and nonlinear interactions.',
        class_order=list(D),tie_atol=EPS,ties='Use smallest direction token ID among scores within tolerance of the maximum.',
        template='Hand-specified detour geometry. Check side k, forward 3 toward G, return k, both perpendicular sides and k in {2,3}. Choose the shortest clear candidate, then the smallest token ID. No BFS fallback.',
        interpretation='BFS is a geometry oracle. Matching or exceeding L24 accuracy shows task sufficiency of a shortcut. It does not establish which algorithm the model uses. Test and gates share families.',
        sha256={str(p.relative_to(RUN)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        fitted={k:m for k,(_,m) in fitted.items()},summaries=result,cases=data,predictions=blocks)

def check(a,b):
    if isinstance(a,dict):
        assert set(a)==set(b)
        for k,v in a.items():check(v,b[k])
    elif isinstance(a,list):
        for v,w in zip(a,b,strict=True):check(v,w)
    elif isinstance(a,float):assert abs(a-b)<1e-10+1e-10*abs(a)
    else:assert a==b

if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['create'],['verify']):raise SystemExit('Use create or verify with assertions on')
    doc=main()
    path=OUT/'interaction.json'
    if sys.argv[1]=='create':
        with path.open('x') as f:json.dump(doc,f,indent=2,allow_nan=False)
    check(doc,json.loads(path.read_bytes()))
    for kind,v in doc['summaries'].items():
        print('PASS',kind,'test/gates',(v['test']['correct'],v['gates']['correct']),
              'both',(v['test']['both_correct'],v['gates']['both_correct']),
              'flips',v['irrelevant_flip'],'agreement',(v['test']['same_as_reference'],v['gates']['same_as_reference']))
