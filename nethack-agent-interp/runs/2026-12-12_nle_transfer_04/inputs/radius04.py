"""Exploratory spatial controls and an independent check of four locked contrasts.
No training. Decisions are based on a single grid, never on an edit pair or its ID.
The empirical observation ceiling uses labels only to count indistinguishable cases.
"""
from collections import Counter,defaultdict,deque
from pathlib import Path
import hashlib,json,math,sys
import numpy as np

O=Path(__file__).resolve().parents[1]/'outputs'
D={'north':(0,-1),'east':(1,0),'south':(0,1),'west':(-1,0)}
NAME={v:k for k,v in D.items()}
OPP={k:NAME[-x,-y] for k,(x,y) in D.items()}
def read(name):return [json.loads(s) for s in (O/name).read_text().splitlines()]
def pos(g,z):
    p=''.join(g)
    assert p.count(z)==1
    i=p.index(z)
    return i%9,i//9
def bearing(g):
    x,y=pos(g,'@')
    a,b=pos(g,'G')
    assert abs(a-x)+abs(b-y)==3
    return NAME[(a-x)//3,(b-y)//3]
def look(g):
    # Relative coordinate (a,b): a steps to the player's right, b steps toward G.
    x,y=pos(g,'@')
    u,v=D[bearing(g)]
    def tile(a,b):
        i=x-a*v+b*u
        j=y+a*u+b*v
        assert 0<=i<9 and 0<=j<9
        return g[j][i]
    return tile,NAME[v,-u],NAME[-v,u]
def decision(g,method):
    tile,left,right=look(g)
    if method=='left':return left,0
    if method=='goal_neighbor':return (right if tile(1,3)=='.' else left),None
    radius={'3x3':1,'5x5':2,'forward_to_goal':3}[method]
    width=min(radius,2)
    def count(s):
        return sum(tile(s*i,j)=='.' for i in range(1,width+1) for j in range(radius+1))
    delta=count(1)-count(-1)
    return (right if delta>0 else left),delta
def ceiling(rows,radius):
    bins=defaultdict(Counter)
    for r in rows:
        g=r['grid']
        x,y=pos(g,'@')
        crop=tuple(line[x-radius:x+radius+1] for line in g[y-radius:y+radius+1])
        bins[bearing(g),crop][r['optimal']]+=1
    ambiguous=[s for s in bins.values() if len(s)>1]
    assert all(len(set(s.values()))==1 for s in ambiguous)
    return dict(n=len(rows),patterns=len(bins),ambiguous_patterns=len(ambiguous),
        ambiguous_rows=sum(sum(s.values()) for s in ambiguous),empirical_max=sum(max(s.values()) for s in bins.values()))
def evaluate(rows,method):
    by_id={r['id']:r for r in rows}
    acts={r['id']:decision(r['grid'],method) for r in rows}
    hits={i:d==by_id[i]['optimal'] for i,(d,_) in acts.items()}
    out=dict(n=len(hits),correct=sum(hits.values()),ties=sum(q==0 for _,q in acts.values()),
             choices={k:v[0] for k,v in acts.items()})
    for mask,name in [(2,'key'),(1,'sham')]:
        pairs=[(r['id'],r['id'][:-1]+str(r['variant']^mask)) for r in rows if not r['variant']&mask]
        assert len(pairs)==64 and all(a[0]==b[0] for a,b in pairs)
        out[name+'_changed']=sum(acts[a][0]!=acts[b][0] for a,b in pairs)
        out[name+'_both']=sum(hits[a] and hits[b] for a,b in pairs)
    return out
def single(rows):
    result=[]
    for a in [1,2,3]:
        for b in range(-3,4):
            count=0
            for r in rows:
                t,l,h=look(r['grid'])
                count+=(h if t(a,b)=='.' else l)==r['optimal']
            result.append(dict(right=a,forward=b,correct=count,reverse=len(rows)-count))
    return result
def switches(rows):
    groups=defaultdict(dict)
    for r in rows:groups[r['family']][r['variant']]=r
    positions={}
    for k,block in groups.items():
        by_role={}
        for mask,label in [(2,'key'),(1,'sham')]:
            edits=[]
            for j in range(4):
                a=look(block[j]['grid'])[0];b=look(block[j^mask]['grid'])[0]
                diff=[(u,v) for u in range(-3,4) for v in range(-3,4) if a(u,v)!=b(u,v)]
                assert len(diff)==2 and diff[0]==(-diff[1][0],diff[1][1])
                edits.append(diff[1])
            assert len(set(edits))==1
            by_role[label]=list(edits[0])
        positions[k]=by_role
    counts={label:Counter(tuple(b[label]) for b in positions.values()) for label in ['key','sham']}
    return dict(by_family=positions,frequencies={a:[dict(right=u,forward=v,n=n) for (u,v),n in sorted(c.items())] for a,c in counts.items()})
def bfs(r):
    # Reverse flood-fill using only displayed walls. Legal steps include revisiting start.
    g=r['grid']
    x,y=pos(g,'@')
    q=deque([pos(g,'G')]);dist={q[0]:0}
    while q:
        a,b=q.popleft()
        for u,v in D.values():
            w=(a+u,b+v)
            if w not in dist and g[b+v][a+u]!='#':
                dist[w]=dist[a,b]+1
                q.append(w)
    costs={k:dist[x+u,y+v]+1 for k,(u,v) in D.items()}
    assert r['distance']==dist[x,y]==7
    assert [k for k,n in costs.items() if n==7]==[r['optimal']]
    assert bearing(g)==r['goal']
    assert r['optimal'] in look(g)[1:]
def verify_main(layouts):
    # Re-derive all four tests by unordered edges and explicit family blocks.
    raw={r['id']:r for r in read('transfer.jsonl')}
    assert len(raw)==len(layouts)==256
    groups=defaultdict(dict)
    for r in layouts:
        bfs(r)
        assert all(raw[r['id']][k]==v for k,v in r.items())
        groups[r['family']][r['condition'],r['variant']]=raw[r['id']]
    grouped=[]
    for key,s in sorted(groups.items()):
        assert len(s)==8
        def accuracy(view):return sum(s[view,j]['pred']==s[view,j]['optimal'] for j in range(4))/4
        def flip(mask):
            edges=[(j,j^mask) for j in range(4) if j<j^mask]
            assert len(edges)==2
            return sum(s['center',a]['pred']!=s['center',b]['pred'] for a,b in edges)/2
        def gap(r,k):
            z=r['patch'][k]['logits'];p=r['optimal']
            return z[p]-z[OPP[p]]
        d=sum(gap(r,'random'+str(j))-gap(r,'erase') for j in range(4) for r in s.values())/32
        grouped.append([accuracy('center')-.5,flip(2)-flip(1),accuracy('center')-accuracy('offset'),d])
    assert len(grouped)==32
    rng=np.random.default_rng(121204)
    idx=np.column_stack([rng.integers(0,8,(20000,8))*4+i for i in range(4)])
    res={}
    for j,values in enumerate(zip(*grouped),1):
        v=np.array(values)
        positive=sum(q>0 for q in values);negative=sum(q<0 for q in values)
        n=positive+negative
        p=min(1.,2*sum(math.comb(n,k) for k in range(min(positive,negative)+1))/2**n)
        res[f'H{j}']=dict(mean=float(v.mean()),plus=positive,minus=negative,zero=len(v)-n,p=p,ci=np.percentile(v[idx].mean(1),[2.5,97.5]).tolist())
    corrected=0.
    for i,k in enumerate(sorted(res,key=lambda k:res[k]['p'])):
        corrected=max(corrected,min(1.,res[k]['p']*(4-i)))
        res[k]['holm']=corrected
    for p in sorted(O.glob('statistics*.json')):
        t=json.loads(p.read_bytes())
        if 'hypotheses' in t:assert t['hypotheses']==res,(p,res,t['hypotheses'])
    return res
def main():
    rows=read('layouts.jsonl')
    result=dict(exploratory=True,
        note='Post hoc. Same held-out backgrounds reused. The true goal bearing is supplied. Relative coordinates (right, forward) are measured after orienting toward G. Count floors in lateral columns +/-1 through +/-radius, on the current row and rows ahead only. Ties go left. forward_to_goal extends the 5x5 rule to include the target row, keeping lateral width two. goal_neighbor reads only (1,3).',
        ceiling_note='Empirical best possible accuracy of a deterministic rule given a centered square crop and goal bearing. Labels are used to count matching inputs, not to decide actions. Edit identity and family ID are withheld.',
        verified_hypotheses=verify_main(rows),
        hashes={f:hashlib.sha256((O/f).read_bytes()).hexdigest() for f in ('layouts.jsonl','transfer.jsonl')})
    for c in ('center','offset'):
        q=[r for r in rows if r['condition']==c]
        assert len(q)==128
        result[c]=dict(rules={m:evaluate(q,m) for m in ['left','3x3','5x5','forward_to_goal','goal_neighbor']},
            observation_ceiling={f'{2*k+1}x{2*k+1}':ceiling(q,k) for k in [1,2,3]},
            single_tile_scan=single(q),switches=switches(q))
    assert result['offset']['switches']==result['center']['switches']
    return result
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['create'],['verify'])
    data=main();dest=O/'radius04.json'
    if sys.argv[1:]==['create']:
        with dest.open('x') as f:json.dump(data,f,indent=2,allow_nan=False)
    assert json.loads(dest.read_bytes())==data
    print('PASS independent family tests, geometric shortcuts and radius ceilings')
    for c in ['center','offset']:
        print(c,{k:[u['correct'],u['key_both'],u['ties']] for k,u in data[c]['rules'].items()})
        print(data[c]['observation_ceiling'])
