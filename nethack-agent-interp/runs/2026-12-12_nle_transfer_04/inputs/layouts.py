"""Two independently switchable pairs of cells. Every switch preserves the number of walls."""
import random,sys,json
from collections import Counter,deque
from policy import O,I,lines,write
from maps import D,OP,point,path,go,rot,canonical
PREV=I.parents[1]/'2026-12-12_nle_detour_03'/'outputs'
N=32
def opt(g,x,y):
    # Distances are computed without passing back through the player.
    dest=(x,y-3)
    ds={dest:0}
    q=deque([dest])
    while q:
        a,b=q.popleft()
        for u,v in D.values():
            t=a+u,b+v
            if t not in ds and t!=(x,y) and g[b+v][a+u]!='#':
                ds[t]=1+ds[a,b]
                q.append(t)
    costs=[1+ds.get((x+u,y+v),900) for u,v in D.values()]
    best=min(costs)
    if best<7 or best>13 or costs.count(best)!=1 or costs.index(best) not in (1,3):return None
    return (costs.index(best)==1),best
def old_keys():
    return {canonical(r['grid']) for file in ['cases.jsonl','gates.jsonl'] for r in lines(PREV/file)}
def simple(g):
    (x,y)=point(g,'@')
    a,b=point(g,'G')
    u,v=(a-x)//3,(b-y)//3
    for i in (1,-1):
        for n in (1,2,3,4):
            s,t=x,y
            for j,k in [(i*v,-i*u)]*n+[(u,v)]*3+[(-i*v,i*u)]*n:
                s+=j;t+=k
                if g[t][s]=='#':break
            else:return True
    return False
def build():
    used=old_keys()
    randoms=random.Random(412041)
    for index in range(N):
        turns=index%4
        x=4
        shift=1 if index//4%2==0 else -1
        condition='center'
        y=4
        fam=condition[0]+'%02d'%index
        for trial in range(1,250001):
            points=[(dx,dy) for dx in range(1,3) for dy in range(-3,4) if dx+abs(dy)>1]
            front,back=randoms.sample(points,2)
            if front[1]>0 or back[1]<-2:continue
            g=[['.' if 0<i<8 and 0<i+shift<8 and 0<j<8 and randoms.random()<.59 else '#' for i in range(9)] for j in range(9)]
            g[y][x]='@'
            g[y-3][x]='G'
            g[y-2][x]='#'
            for u,v in D.values():g[y+v][x+u]='.'
            batch=[]
            for k in range(4):
                for (u,v),side in ((front,k//2),(back,k%2)):
                    g[y+v][x-u],g[y+v][x+u]=('.','#') if side==0 else ('#','.')
                result=opt(g,x,y)
                if not result or result[0]!=bool(k//2):break
                if batch and result[1]!=batch[0]['distance']:break
                grid=[''.join(s) for s in g]
                for j in range(turns):grid=rot(grid)
                goal=list(D)[turns]
                move=list(D)[(turns+(-1 if k<2 else 1))%4]
                batch.append(dict(id=fam+'_'+str(k),family=fam,condition=condition,variant=k,
                    goal=goal,optimal=move,grid=grid,distance=result[1],attempt=trial,
                    seed=601000+100*(condition=='offset')+4*index+k))
            if len(batch)<4:continue
            if any(simple(r['grid']) for r in batch):continue
            translated=[]
            for r in batch:
                g=r['grid']
                for j in range((-turns)%4):g=rot(g)
                g=[('#'+s[:-1] if shift==1 else s[1:]+'#') for s in g]
                for j in range(turns):g=rot(g)
                translated.append(dict(r,condition='offset',grid=g,id='o'+r['id'][1:],seed=r['seed']+1000))
            batch+=translated
            keys={canonical(r['grid']) for r in batch}
            if len(keys)!=8 or used&keys:continue
            used.update(keys)
            for r in batch:
                r['route']=path(r['grid'])
                r['simple']=simple(r['grid'])
                yield r
            break
        else:raise ValueError(fam)
def validate(items):
    assert len(items)==8*N
    keys=set()
    for r in items:
        grid=r['grid']
        keys.add(canonical(grid))
        p=point(grid,'@')
        g=point(grid,'G')
        assert tuple((a-b)//3 for a,b in zip(g,p))==D[r['goal']]
        assert all(go(grid,p,d)!=p for d in D)
        costs={d:len(path(grid,go(grid,p,d)))+1 for d in D}
        assert min(costs.values())==r['distance']==len(r['route'])
        assert [d for d,n in costs.items() if n==r['distance']]==[r['optimal']]==[r['route'][0]]
    assert len(keys)==len(items) and not keys&old_keys()
    for j in range(0,len(items),4):
        q=items[j:j+4]
        assert len(set((r['family'],r['distance'],r['goal'],''.join(r['grid']).count('#')) for r in q))==1
        assert len(set(r['optimal'] for r in q))==2
        for r in q:
            for m in (1,2,3):
                v=q[r['variant']^m]
                assert sum(x!=y for x,y in zip(''.join(r['grid']),''.join(v['grid'])))==2*m.bit_count()
                assert v['optimal']==(r['optimal'] if m==1 else OP[r['optimal']])
    print('PASS',len(keys),Counter(r['distance'] for r in items),Counter(r['simple'] for r in items))
if __name__=='__main__':
    items=list(build())
    validate(items)
    p=O/'layouts.jsonl'
    if sys.argv[1:]==['create']:
        with p.open('x') as f:
            for r in items:write(f,r)
    assert items==lines(p)
