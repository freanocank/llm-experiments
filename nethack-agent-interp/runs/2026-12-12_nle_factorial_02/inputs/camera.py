"""Hold true target direction fixed, displace the player and conflict screen position."""
import sys,random,json,time,hashlib
from collections import Counter,defaultdict
import numpy as np
from lock import R,check,now,digest
from policy import O,I,Local,Harness,lines,write,choose,DIR,PREFIX,SCHEMA
from study import D,maps,text,tokenize,correct
from verify_transfer import vector_hash,unpack
LOCK=R/'camera-lock.json'
VECTORS=O/'camera_vectors.npz'
RAW=O/'camera.jsonl'
SITES={(24,16):'L24_O16',(24,10):'L24_O10',(32,16):'L32_O16'}
DELTA=dict(north=(0,-2),east=(2,0),south=(0,2),west=(-2,0))
def freeze(create=False):
    check()
    files={k:digest(R/k) for k in ['freeze.json','probe-lock.json','inputs/camera-plan.md','inputs/camera.py',
         'inputs/camera_probe.py','inputs/verify_transfer.py','inputs/binding_probe.py','outputs/probe.json','outputs/vectors.npz']}
    if create:
        assert not RAW.exists() and not VECTORS.exists()
        with LOCK.open('x') as f:json.dump(dict(utc=now(),files=files),f,indent=2)
    assert json.loads(LOCK.read_text())['files']==files
    print('PASS camera lock',digest(LOCK))
def pos(grid,c):
    [(x,y)]=[(x,y) for y,row in enumerate(grid) for x,v in enumerate(row) if v==c]
    return (x,y)
def tasks():
    pool=[]
    for row in maps('test'):
        i=row['id']
        order=['east','north','west','south'] if int(i[1:])%2==0 else ['west','south','east','north']
        for g,screen in zip(D,order,strict=True):
            raw=row['grids'][g]
            dx,dy=[v-u for v,u in zip(DELTA[screen],DELTA[g],strict=True)]
            assert abs(dx)==abs(dy)==2
            grid=[''.join(raw[y-dy][x-dx] if 0<=x-dx<9 and 0<=y-dy<9 else '?' for x in range(9)) for y in range(9)]
            px,py=pos(grid,'@')
            gx,gy=pos(grid,'G')
            assert (px-4,py-4)==(dx,dy)
            assert (gx-px,gy-py)==DELTA[g] and (gx-4,gy-4)==DELTA[screen]
            pool.append(dict(id=i,goal=g,absolute=screen,offset=[dx,dy],grid=grid))
    assert len(pool)==192
    random.Random(120214).shuffle(pool)
    return pool
def checkpairs(rows):
    groups=defaultdict(list)
    for r in rows:groups[r['id'],tuple(r['offset'])].append(r['input_ids'])
    assert len(groups)==96
    for a,b in groups.values():
        assert sum(x!=y for x,y in zip(a,b,strict=True))==2
def preflight():
    tok=tokenize()
    checkpairs([dict(r,input_ids=tok.encode(text(r['grid']),add_special_tokens=False)) for r in tasks()])
    print('PASS 96 pairs, shifted views')
def run():
    import mlx.core as mx
    local=Local()
    layers=local.model.language_model.model.layers
    depth={id(layer):j for j,layer in enumerate(layers,1)}
    assert len(depth)==32
    cls=type(layers[0])
    original=cls.__call__
    vectors={}
    start=time.monotonic()
    def capture(layer,*args,**kwargs):
        out=original(layer,*args,**kwargs)
        d=depth[id(layer)]
        site=SITES.get((d,positions[d]))
        positions[d]+=1
        if site:
            assert out.dtype==mx.bfloat16 and out.shape==(1,1,2560)
            name=case['id']+'_'+case['goal']+'_'+site
            assert name not in vectors
            vectors[name]=np.asarray(out.view(mx.uint16),dtype='<u2').reshape(2560).copy()
            hashes[name]=vector_hash(vectors[name])
        return out
    cls.__call__=capture
    try:
        with RAW.open('x') as fp,Harness() as agent:
            for n,case in enumerate(tasks(),1):
                positions=dict.fromkeys(depth.values(),0)
                hashes={}
                row=agent.proposal(text(case['grid']),local)
                assert set(positions.values())=={17} and len(hashes)==3
                write(fp,dict(**case,**row,captures=hashes,centered=correct(row,1)))
                if n%32==0:print('camera',n,'/ 192',round(time.monotonic()-start,2),flush=True)
    finally:cls.__call__=original
    with VECTORS.open('xb') as fp:np.savez(fp,**vectors)
def verify(tokens=False):
    rows=lines(RAW)
    checkpairs(rows)
    tok=tokenize() if tokens else None
    with np.load(VECTORS,allow_pickle=False) as archive:
        assert len(archive.files)==576
        for r,c in zip(rows,tasks(),strict=True):
            assert all(r[k]==v for k,v in c.items())
            assert r['messages']==[dict(role='system',content='你是一个游戏助手。请按用户要求选择下一步。'),
                                    dict(role='user',content=text(c['grid']))]
            assert r['tools']==[dict(type='function',function=SCHEMA)]
            if tokens:assert tok.encode(r['rendered'],add_special_tokens=False)==r['input_ids']
            assert r['prefix_ids']==PREFIX and choose(r['logits'])==r['action'] and correct(r,1)==r['centered']
            assert r['agent']==dict(type='result',requested=1,actions=[r['action']])
            for site in SITES.values():
                k=r['id']+'_'+r['goal']+'_'+site
                raw=archive[k]
                assert vector_hash(raw)==r['captures'][k] and np.isfinite(unpack(raw)).all()
    for a in ['action','centered']:
        print(a,Counter('relative' if r[a]==r['goal'] else 'absolute' if r[a]==r['absolute'] else 'other' for r in rows))
    print('PASS 192 shifted displays, 576 BF16 vectors')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    op=sys.argv[1]
    assert op in ['freeze','preflight','run','verify']
    if op=='preflight':preflight()
    else:
        freeze(op=='freeze')
        if op=='run':run()
        if op in ['verify','run']:verify('--tokenizer' in sys.argv)
