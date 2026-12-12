"""Offline fifth-round audit of fourth-round Qwen3.5-4B residuals. No model imports."""
from collections import Counter, defaultdict, deque
from itertools import combinations
from pathlib import Path
from fractions import Fraction
import hashlib
import json
import sys
import numpy as np

I = Path(__file__).resolve().parent
O = I.parent / 'outputs'
P = I.parents[1] / '2026-12-12_nle_transfer_04' / 'outputs'
SOURCES = ('layouts.jsonl','transfer.jsonl','transfer.npz',
           'checker_maps.jsonl','checker_calls.jsonl','checker.npz')
DIR = ('north','east','south','west')
V = ((0,-1),(1,0),(0,1),(-1,0))
TOKEN = (59810,58463,64240,10717)
EPS = 1e-10

def sha(data):
    return hashlib.sha256(data).hexdigest()

def sources():
    paths = [P / name for name in SOURCES] + [I / 'probe_plan.md', Path(__file__).resolve()]
    return {str(p.relative_to(I.parents[1])): sha(p.read_bytes()) for p in paths}

def load(name):
    rows = [json.loads(x) for x in (P / name).read_text().splitlines()]
    assert len({r['id'] for r in rows}) == len(rows)
    return {r['id']: r for r in rows}

def geometry(grid):
    assert len(grid)==9 and all(len(row)==9 and set(row)<=set('.@G#') for row in grid)
    def find(c):
        text = ''.join(grid)
        assert text.count(c)==1
        return text.index(c)%9, text.index(c)//9
    x,y = start = find('@')
    gx,gy = goal = find('G')
    heading = V.index(((gx-x)//3,(gy-y)//3))
    u,v = V[heading]
    assert (gx-x,gy-y)==(3*u,3*v)
    cells = {(i,j):c for j,row in enumerate(grid) for i,c in enumerate(row) if c!='#'}
    # Canonicalize the entire walkable set about @. G fixes rotation, reflection remains.
    points = {(-(i-x)*v+(j-y)*u,(i-x)*u+(j-y)*v):c for (i,j),c in cells.items()}
    canon = min(tuple(sorted((s*a,b,c) for (a,b),c in points.items())) for s in (-1,1))
    delta = sum(s for s in (-1,1) for a in (1,2) for b in range(4) if points.get((s*a,b))=='.')
    q,dist = deque([goal]), {goal:0}
    while q:
        i,j = q.popleft()
        for a,b in V:
            p = i+a,j+b
            if p in cells and p not in dist:
                dist[p] = dist[i,j]+1
                q.append(p)
    answers = [k for k,(a,b) in enumerate(V) if dist.get((x+a,y+b))==dist[start]-1]
    assert len(answers)==1 and (answers[0]-heading)%2==1
    return canon, delta, heading, answers[0], dist[start], points

def sample():
    rows, vecs, shapes = [], [], defaultdict(list)
    for dataset, maps, ledger, archive in [('A',*SOURCES[:3]),('B',*SOURCES[3:])]:
        tasks, calls = load(maps), load(ledger)
        assert tasks.keys()==calls.keys()
        with np.load(P / archive,allow_pickle=False) as z:
            for name,r in sorted(tasks.items()):
                a=calls[name]
                g=r['grid']
                shape,delta,h,y,dist,points=geometry(g)
                assert DIR[h]==r['goal'] and DIR[y]==r['optimal']==r['route'][0]
                if dataset=='A':
                    assert all(a[k]==v for k,v in r.items())
                    ref,raw,hv = a['captures']['24'],a,z[name+'_L24']
                    group,view = r['family'],r['condition']
                    fold=int(group[1:])//4%4
                    assert dist==7 and abs(delta)==1
                else:
                    ref,raw,hv = a['sha256'],a['raw'],z[name]
                    group,view = name.rsplit('_',1)[0],r['condition']
                    fold=r['index']//4
                    diag=tuple(points.get((i,j),'#') for j in (2,1) for i in (-2,2))
                    assert diag==(('.','#','#','.'),('#','.','.','#'))[r['variant']]
                    assert dist==9
                assert hv.dtype.str=='<u2' and hv.shape==(2560,) and sha(hv.tobytes())==ref
                assert len(raw['prefix_ids'])==16 and len(raw['input_ids'])==462
                assert raw['messages'][1]['content'].splitlines()[-9:]==[' '.join(line) for line in g]
                assert raw['agent']['actions']==[raw['action']]
                decoded=(hv.astype('<u4')<<16).view('<f4').astype(np.float64)
                assert np.isfinite(decoded).all()
                vecs.append(decoded)
                shapes[shape].append((dataset,group,r['variant'],view))
                count=(h+(1 if delta>0 else -1))%4
                if dataset=='A':assert count==y
                rows.append(dict(id=name,dataset=dataset,group=group,fold=fold,view=view,
                    variant=r['variant'],grid=g,goal=h,true=y,count=count,delta=delta,
                    raw=DIR.index(raw['action']),frozen=DIR.index(a['pred'])))
    assert len(rows)==384 and len(shapes)==256
    for items in shapes.values():
        if items[0][0]=='B':assert len(items)==1
        else:
            assert len(items)==2 and items[0][:3]==items[1][:3]
            assert {x[3] for x in items}=={'center','offset'}
    return rows,np.stack(vecs)

def edges(rows):
    groups=defaultdict(dict)
    for i,r in enumerate(rows):
        group=groups[r['group']]
        assert (r['view'],r['variant']) not in group
        group[r['view'],r['variant']]=i
    assert len(groups)==96
    pairs=defaultdict(list)
    for name,group in sorted(groups.items()):
        first=rows[next(iter(group.values()))]
        assert len({(rows[i]['fold'],rows[i]['goal']) for i in group.values()})==1
        if first['dataset']=='A':
            assert len(group)==8
            for view in ['center','offset']:
                for k,mask in [('key',2),('sham',1)]:
                    for j in range(4):
                        if not (j&mask):
                            pairs['A',k].append((group[view,j],group[view,j^mask]))
        else:
            assert len(group)==2
            k=first['view']
            i,j=group[k,0],group[k,1]
            x,y=rows[i],rows[j]
            assert x['delta']==y['delta']
            for g,h in [(x['grid'],y['grid']),(list(zip(*x['grid'])),list(zip(*y['grid'])))]:
                assert [t.count('#') for t in g]==[t.count('#') for t in h]
            pairs['B',k].append((i,j))
    for (a,k),pp in pairs.items():
        assert len(pp)==(128 if a=='A' else 32)
        assert len({i for p in pp for i in p})==len(pp)*2
        assert all((rows[i]['true']!=rows[j]['true'])==(k=='key') for i,j in pp)
    return pairs

def ridge(x,y,test):
    # Same relative regularization as 04. No mean estimates from test rows.
    mu=x.mean(0)
    u=x-mu
    gram=u@u.T
    lam=np.trace(gram)/len(x)
    prior=y.mean(0)
    if lam==0:return np.tile(prior,(len(test),1))
    w=u.T@np.linalg.solve(gram+lam*np.eye(len(x)),y-prior)
    return (test-mu)@w+prior

def summarize(R,ids,pairs,pred):
    assert set(pred)==set(ids)
    hit={i:int(d==R[i]['true']) for i,d in pred.items()}
    out=dict(n=len(ids),correct=sum(hit.values()),groups=len({R[i]['group'] for i in ids}))
    for k,pp in pairs.items():
        t=[(i,j) for i,j in pp if i in pred]
        assert all(j in pred for i,j in t)
        out[k]=dict(pairs=len(t),correct=sum(hit[i]+hit[j] for i,j in t),
                    both=sum(hit[i]*hit[j] for i,j in t),changed=sum(pred[i]!=pred[j] for i,j in t))
    return out

def sign(n):
    return 1 if n>EPS else -1 if n< -EPS else 0

def ranked_null(R,keys,margin):
    """Diagnostic exact reference. Preserve 4 of 8 left→right at each bearing."""
    obs=0
    totals=Counter({0:1})
    for h in range(4):
        group=[(i,j) for i,j in keys if R[i]['goal']==h]
        assert len(group)==8
        true=[1 if R[j]['true']==(h+1)%4 else -1 for i,j in group]
        assert sum(true)==0
        response=[sign(margin[j]-margin[i]) for i,j in group]
        obs+=sum(1+t*r for r,t in zip(response,true))
        hist=Counter(sum(1+s*(1 if n in inds else -1) for n,s in enumerate(response))
                     for inds in combinations(range(8),4))
        new=Counter()
        for a,m in totals.items():
            for b,n in hist.items():new[a+b]+=m*n
        totals=new
    assert sum(totals.values())==70**4
    tail=sum(n for h,n in totals.items() if abs(h-32)>=abs(obs-32))
    return dict(points=obs/2,assignments=70**4,tail=tail,tail_fraction=round(tail/70**4,8))

def diagnostic(R,pp,pred,margin,exact=False):
    keys=pp['key']
    nonzero=[(i,j) for i,j in keys if R[i]['delta']!=0]
    assert len(nonzero)==17
    def signed(seq):
        z=Counter(sign(x) for x in seq)
        return dict(positive=z[1],negative=z[-1],tie=z[0])
    byfloor=signed((margin[i]+margin[j])*R[i]['delta'] for i,j in nonzero)
    rank=signed((margin[j]-margin[i])*(1 if R[j]['true']==(R[j]['goal']+1)%4 else -1) for i,j in keys)
    bad=[x for p in nonzero for x in p if R[x]['true']!=R[x]['count']]
    assert len(bad)==17
    conflict=Counter('floor' if pred[x]==R[x]['count'] else 'route' if pred[x]==R[x]['true'] else 'off_axis' for x in bad)
    d=dict(nonzero_pairs=17,floor_side_mean=byfloor,rank=rank,
           misleading_single={k:conflict[k] for k in ['floor','route','off_axis']})
    if exact:d['reference']=ranked_null(R,keys,margin)
    return d

def fit_pair(R,pp,features):
    """Use only the visible orientation of the four edits to order pair differences."""
    result={}
    for task in ('changed','orientation'):
        pairs=sorted(pp['key']+pp['sham'] if task=='changed' else pp['key'])
        y=np.array([int(R[i]['true']!=R[j]['true'] if task=='changed' else
                        R[j]['true']==(R[j]['goal']+1)%4) for i,j in pairs])
        assert y.sum()==len(y)//2
        folds=np.array([R[i]['fold'] for i,j in pairs])
        byname={}
        for name,features0 in features.items():
            x=np.stack([features0[j]-features0[i] for i,j in pairs])
            logits=np.zeros(len(y))
            for f in range(4):
                test=folds==f
                assert 2*y[test].sum()==sum(test)==len(y)//4
                assert len({R[i]['group'] for i,j in pairs})==len(pairs)
                logits[test]=ridge(x[~test],np.eye(2)[y[~test]],x[test])[:,1]-.5
            decisions=(logits>EPS).astype(int)
            ties=np.abs(logits)<=EPS
            hits=decisions==y
            byname[name]=dict(n=len(y),correct=int(hits.sum()),ties=int(ties.sum()),
                fold_correct=[int(hits[folds==f].sum()) for f in range(4)],
                predictions={R[i]['group']:dict(actual=int(y[k]),prediction=int(decisions[k]),
                           margin=round(float(logits[k]),8)) for k,(i,j) in enumerate(pairs)})
        result[task]=byname
    return result

def analyze():
    R,H=sample()
    edges0=edges(R)
    goal=np.eye(4)[[r['goal'] for r in R]]
    cells=np.stack([np.eye(4)[['.@G#'.index(c) for c in ''.join(r['grid'])]].ravel() for r in R])
    x=dict(L24=H,cells=cells,by_bearing=(goal[:,:,None]*cells[:,None,:]).reshape(len(R),-1))
    y=np.eye(4)[[r['true'] for r in R]]
    pools={d:[i for i,r in enumerate(R) if r['dataset']==d] for d in 'AB'}
    pool_edges={d:{k:edges0[d,k] for k in ('key','sham')} for d in 'AB'}
    out=dict(counts=dict(A=256,B=128,canonical_shapes=256,groups=96,width=H.shape[1]),
             reference={},decoders={},diagnostics={},pair_decoders=fit_pair(R,pool_edges['B'],x))
    plans={'A_to_B':('A','B'),'center_to_B':('A','B'),'B_to_A':('B','A'),
           'A_oof':('A','A'),'B_oof':('B','B')}
    for d,ids in pools.items():
        out['reference'][d]={name:summarize(R,ids,pool_edges[d],{i:R[i][name] for i in ids})
                              for name in ['count','frozen','raw']}
    for plan,(s,t) in plans.items():
        ids=pools[t]
        sets=[]
        for fold in (range(4) if s==t else [None]):
            tr=[i for i in pools[s] if (fold is None or R[i]['fold']!=fold) and
                 (plan!='center_to_B' or R[i]['view']=='center')]
            te=[i for i in ids if fold is None or R[i]['fold']==fold]
            assert not {R[i]['group'] for i in tr}&{R[i]['group'] for i in te}
            assert np.all(y[tr].sum(0)==len(tr)//4) and np.all(y[te].sum(0)==len(te)//4)
            sets.append((tr,te))
        assert sorted(i for tr,te in sets for i in te)==sorted(ids)
        out['decoders'][plan]={}
        for name,X in x.items():
            pred,margin={},{}
            ties=0
            for tr,te in sets:
                z=ridge(X[tr],y[tr],X[te])
                assert np.isfinite(z).all()
                for i,score in zip(te,z):
                    h=R[i]['goal']
                    right,left=(h+1)%4,(h-1)%4
                    tied=[k for k,s0 in enumerate(score) if s0>=score.max()-EPS]
                    ties+=len(tied)>1
                    pred[i]=min(tied,key=TOKEN.__getitem__)
                    margin[i]=float(score[right]-score[left])
                    R[i].setdefault('fits',{}).setdefault(plan,{})[name]=dict(
                        prediction=DIR[pred[i]],scores=[round(float(t),8) for t in score],
                        right_minus_left=round(margin[i],8))
            summary=summarize(R,ids,pool_edges[t],pred)
            summary.update(ties=ties,train_per_fold=len(sets[0][0]),test_per_fold=len(sets[0][1]),
                           folds=len(sets))
            out['decoders'][plan][name]=summary
            if t=='B':
                out['diagnostics'].setdefault(plan,{})[name]=diagnostic(R,pool_edges[t],pred,margin,plan=='A_to_B')
    assert out['decoders']['A_oof']['L24']['correct']==174
    assert out['decoders']['A_oof']['cells']['correct']==162
    assert out['decoders']['A_oof']['by_bearing']['correct']==180
    assert out['reference']['B']['frozen']['correct']==61
    for r in R:
        for field in ['goal','true','count','raw','frozen']:r[field]=DIR[r[field]]
    return out,R

def dumps(doc):
    return json.dumps(doc,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':'))

def main():
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    create=sys.argv[1]=='create'
    lock=O/'probe_sources.json'
    data=O/'probe_predictions.jsonl'
    result=O/'probe_summary.json'
    files=sources()
    if create:
        assert not any(p.exists() for p in (lock,data,result))
        with lock.open('x') as f:json.dump(files,f,indent=2,sort_keys=True)
    assert json.loads(lock.read_bytes())==files
    summary,rows=analyze()
    assert sources()==files
    raw=''.join(dumps(r)+'\n' for r in rows).encode()
    summary['hashes']={data.name:sha(raw),lock.name:sha(lock.read_bytes())}
    if create:
        with data.open('xb') as f:f.write(raw)
        with result.open('x') as f:json.dump(summary,f,indent=2,sort_keys=True,allow_nan=False)
    assert data.read_bytes()==raw
    assert json.loads(result.read_bytes())==summary
    print('PASS offline probes',sys.argv[1],summary['counts'])
    for k,row in summary['decoders'].items():
        print(k,{f:[v['correct'],v['key']['both'],v['key']['changed'],v['sham']['both'],v['sham']['changed']] for f,v in row.items()})
    print('key diagnostics',summary['diagnostics']['A_to_B'])
    for task,t in summary['pair_decoders'].items():
        print(task,{n:[p['correct'],p['n'],p['ties']] for n,p in t.items()})
    print('summary SHA-256',sha(result.read_bytes()))

if __name__=='__main__':main()
