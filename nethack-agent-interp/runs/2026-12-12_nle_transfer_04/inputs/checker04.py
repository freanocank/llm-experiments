"""Post-hoc falsification. One identical diagonal flip, four possible route responses.
Every row, column, front-half count and the 3x3 view are held fixed within pairs.
"""
import json,sys,time,random,datetime
from collections import Counter
from policy import O,I,lines,write,DIR,Harness,choose
from transfer import fit,sha,changes,Replay,bits,unpack,fingerprint,freeze
from layouts import opt,old_keys
from maps import D,OP,go,path,point,question,rot,canonical
import numpy as np
def generate():
    rng=random.Random(184521)
    used=old_keys()|{canonical(r['grid']) for r in lines(O/'layouts.jsonl')}
    counts=Counter()
    for trial in range(1,1000001):
        g=[['.' if 1<=x<=7 and 1<=y<=7 and rng.random()<.61 else '#' for x in range(9)] for y in range(9)]
        g[4][4]='@';g[1][4]='G';g[2][4]='#'
        g[3][4]=g[5][4]=g[4][3]=g[4][5]='.'
        q=[];pattern=''
        for j in range(2):
            g[2][2]=g[3][6]='.' if j==0 else '#'
            g[2][6]=g[3][2]='#' if j==0 else '.'
            result=opt(g,4,4)
            if not result or result[1]!=9:break
            pattern+=str(int(result[0]))
            q.append([''.join(row) for row in g])
        if len(q)!=2 or counts[pattern]==16:continue
        keys=set(map(canonical,q))
        if keys&used or len(keys)!=2:continue
        used.update(keys)
        idx=counts[pattern]
        counts[pattern]+=1
        turns=idx%4
        for k,grid in enumerate(q):
            for _ in range(turns):grid=rot(grid)
            target=list(D)[turns]
            optimum=list(D)[(turns+(1 if pattern[k]=='1' else -1))%4]
            yield dict(id=f'b{idx:02d}_{pattern}_{k}',condition='key' if pattern[0]!=pattern[1] else 'sham',
               pattern=pattern,index=idx,variant=k,trial=trial,seed=790000+8*idx+int(pattern,2)*2+k,grid=grid,
               optimal=optimum,goal=target,route=path(grid))
        if sum(counts.values())==64:return
    raise RuntimeError(counts)
def invariants(rows):
    assert len(rows)==128
    for r in rows:
        g=r['grid']
        assert r['route']==path(g) and len(path(g))==9
        assert [d for d in D if 1+len(path(g,go(g,(4,4),d)))==9]==[r['optimal']]
    for r,s in zip(rows[::2],rows[1::2]):
        assert r['id'][:-1]==s['id'][:-1]
        g,h=r['grid'],s['grid']
        assert sum(x!=y for x,y in zip(''.join(g),''.join(h)))==4
        for a,b in zip(g+rot(g),h+rot(h)):assert a.count('#')==b.count('#')
        assert [a[3:6] for a in g[3:6]]==[a[3:6] for a in h[3:6]]
        assert (r['optimal']==s['optimal'])==(r['condition']=='sham')
    for d in D:
        for k in [0,1]:
            group=[r for r in rows if r['goal']==d and r['variant']==k]
            assert set(Counter(r['pattern'] for r in group).values())=={4}
            assert len(group)==16
            normalized=[]
            for r in group:
                g=r['grid']
                for _ in range((-list(D).index(d))%4):g=rot(g)
                normalized.append(tuple(g[y][x] for x,y in ((2,2),(6,2),(2,3),(6,3))))
            assert len(set(normalized))==1
def lock(create=False):
    freeze()
    files={p.name:sha(p) for p in [I/'checker04.py',I.parent/'transfer-lock.json',O/'checker_maps.jsonl',O/'statistics_v2.json',O/'radius04.json']}
    dest=I.parent/'checker-lock.json'
    if create:
        with dest.open('x') as f:json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=files,
           reason='Exploratory follow-up to the floor-count shortcut. Fixed 03 decoder, no tuning. 16 per response pattern. Each flip preserves total, row and column counts. Descriptive counts only.'),f,indent=2)
    assert json.loads(dest.read_bytes())['files']==files
def run():
    import mlx.core as mx
    rows=lines(O/'checker_maps.jsonl')
    t=time.monotonic()
    fitted=fit()
    random.Random(184522).shuffle(rows)
    v={}
    with Harness() as a,Replay() as m,(O/'checker_calls.jsonl').open('x') as f:
        for j,r in enumerate(rows,1):
            m.mode='base';m.state={};m.saved={};m.pos=-1
            raw=a.proposal(question(r['grid']),m.local)
            assert m.pos==16 and len(raw['input_ids'])==462
            h=v[r['id']]=bits(m.saved[24,'residual'])
            pred,alts=changes(fitted,h,r['id'])
            def modified(messages,tools,free):
                assert not free and messages==raw['messages'] and tools==raw['tools']
                vec=mx.array(alts['steer']).view(mx.bfloat16).reshape(1,1,-1)
                return m.run(m.state,{(24,'residual'):vec},[(24,'residual')])
            steer=a.proposal(question(r['grid']),modified)
            write(f,dict(id=r['id'],raw=raw,steer=steer,pred=pred,sha256=fingerprint(h)))
            if j%16==0:print('checker',j,round(time.monotonic()-t,2),flush=True)
    with (O/'checker.npz').open('xb') as f:np.savez(f,**v)
def rule(r):
    g=r['grid'];n=list(D).index(r['goal'])
    for _ in range((-n)%4):g=rot(g)
    counts=[sum(g[y][x]=='.' for y in range(1,5) for x in xs) for xs in [(2,3),(5,6)]]
    return list(D)[(n+(1 if counts[1]>counts[0] else -1))%4]
def verify(create=False):
    rows=lines(O/'checker_maps.jsonl')
    invariants(rows)
    a={r['id']:r for r in lines(O/'checker_calls.jsonl')}
    assert len(a)==len(rows)
    fitted=fit()
    with np.load(O/'checker.npz') as v:
        for r in rows:
            x=a[r['id']]
            h=v[r['id']]
            pred,alts=changes(fitted,h,r['id'])
            assert pred==x['pred'] and fingerprint(h)==x['sha256']
            assert x['raw']['messages'][1]['content']==question(r['grid'])
            for k in ['raw','steer']:
                assert x[k]['agent']['actions']==[x[k]['action']]==[choose(x[k]['logits'])]
            assert x['steer']['events']==[dict(layer=24,site='residual',before=fingerprint(h),after=fingerprint(alts['steer']))]
            r.update(raw=x['raw']['action'],steer=x['steer']['action'],probe=pred,rule=rule(r))
    out={}
    for k in ['raw','steer','probe','rule']:
        out[k]={}
        for kind in ('key','sham'):
            q=[r for r in rows if r['condition']==kind]
            hit=lambda r:r[k]==r['optimal']
            out[k][kind]=dict(n=len(q),correct=sum(map(hit,q)),changed=sum(x[k]!=y[k] for x,y in zip(q[::2],q[1::2])),
                 both=sum(hit(x) and hit(y) for x,y in zip(q[::2],q[1::2])))
    assert out['rule']['key']['changed']==out['rule']['sham']['changed']==0
    dest=O/'checker_summary.json'
    if create:
        with dest.open('x') as f:json.dump(out,f,indent=2)
    assert json.loads(dest.read_bytes())==out
    print('PASS checker',out)
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='maps':
        rows=list(generate())
        invariants(rows)
        print('maps',len(rows),max(r['trial'] for r in rows))
        with (O/'checker_maps.jsonl').open('x') as fp:
            for r in rows:write(fp,r)
    else:
        assert mode in ['freeze','run','verify','regenerate']
        lock(mode=='freeze')
        if mode=='regenerate':assert list(generate())==lines(O/'checker_maps.jsonl')
        if mode=='run':run()
        if mode in ['run','verify']:verify(mode=='run')
