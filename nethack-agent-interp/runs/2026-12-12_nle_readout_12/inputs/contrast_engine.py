"""Separate NLE starts with orthogonal target labels, at fixed two-key distance."""
import sys
from wild_engine import isolated,replay,boot,position,__version__
from wild_design import *
from collections import Counter
LOCK=O/'contrast_map_lock.json'
MAP=O/'contrast_seeds.json'
START=SEED
def guard(mode):
    check()
    h={q.name:sha(q) for q in [I/'contrast_engine.py',I/'maps_plan.md',O/'wild_lock.json']}
    if mode=='freeze':
        assert not MAP.exists()
        save(LOCK,dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=h))
    assert load(LOCK)['files']==h
def branch(e,t,a):
    z=replay(e,t,[a],True)
    if z['status']!='active' or not z['steps'][0]['moved']:return
    rest=shortest(z['steps'][0]['frame'],t['goal'])
    seq=[a]+rest
    if len(seq)!=2+2*int(a!=t['axis']):return
    done=replay(e,t,seq,True)
    if done['status']!='goal' or done['steps'][:1]!=z['steps']:return
    return dict(path=seq,hashes=[k['frame']['hash'] for k in done['steps']],positions=[k['position'] for k in done['steps']])
def canonical(crop):
    # Both wall glyphs are walls, even when an axis is transposed.
    g=tuple(row.replace('-','#').replace('|','#') for row in crop)
    assert len(g)==9 and all(len(row)==9 for row in g)
    options=[]
    for _ in range(4):
        options.extend((g,g[::-1]))
        g=tuple(''.join(row) for row in zip(*g[::-1],strict=True))
    return min(options)
def create(e):
    tags=[(axis,first) for _ in range(3) for first in ('target','legend') for axis in D]
    prior=[t for path in UPSTREAM for t in load(path)['fixtures']]
    assert len(UPSTREAM)==9 and len(prior)==328
    seeds={t['seed'] for t in prior}
    screens={key(t['initial']['screen']) for t in prior}
    crops={canonical(visible(dict(goal=[-1,-1]),t['initial'])) for t in prior}
    print('UPSTREAM',len(UPSTREAM),'files',len(prior),'rooms',len(crops),'canonical crops',flush=True)
    tasks=[];skips=[];seed=START
    for j,(axis,first) in enumerate(tags):
        while True:
            assert seed<START+100000
            k=seed;seed+=1
            s=boot(e,k);pos=position(s);g=s['screen']
            if not s['normal'] or s['terminal'] or any(s['misc']) or s['blstats'][12]!=1:why='not_ready'
            elif set(''.join(g))-set(' .@|-+') or ''.join(g).count('@')!=1:why='symbols'
            elif any(walk(g,pos,a)!='.' for a in D):why='neighbor'
            elif any(cell(g,step(step(pos,a),a))!='.' for a in (axis,CLOCKWISE[axis])):why='endpoints'
            else:
                meta=dict(id=f'u{j:02d}',seed=k,start=list(pos),initial=s,axis=axis,first=first,targets={})
                crop=bare(visible(dict(start=pos,goal=[-1,-1]),s))
                if k in seeds or key(g) in screens or canonical(crop) in crops:why='duplicate'
                else:
                    for label,a in [('A',axis),('B',CLOCKWISE[axis])]:
                        goal=list(step(step(pos,a),a))
                        task=dict(meta,axis=a,goal=goal)
                        refs={b:branch(e,task,b) for b in D}
                        if not all(refs.values()):break
                        meta['targets'][label]=dict(axis=a,goal=goal,refs=refs)
                    if len(meta['targets'])==2:
                        seeds.add(k);screens.add(key(g));crops.add(canonical(crop))
                        tasks.append(meta)
                        print(j,k,flush=True)
                        break
                    why='routes'
            skips.append(dict(seed=k,slot=j,reason=why,initial=s['hash']))
    assert len(tasks)==24 and Counter((t['axis'],t['first']) for t in tasks)==Counter(tags)
    for t in tasks:
        aa,bb=(t['targets'][label] for label in 'AB')
        x,y=t['start'];dx,dy=aa['goal'][0]-x,aa['goal'][1]-y
        assert aa['axis']==t['axis'] and dx*dx+dy*dy==4 and bb['goal']==[x-dy,y+dx]
    lengths=Counter(len(ref['path']) for t in tasks for target in t['targets'].values() for ref in target['refs'].values())
    assert lengths=={2:48,4:144}
    print('SCREENED',seed-START,'ROUTES',dict(lengths),'REJECTED',dict(Counter(s['reason'] for s in skips)))
    return dict(nle=__version__,fixtures=tasks,rejections=skips)
if __name__=='__main__':
    mode=sys.argv[1]
    assert __debug__ and mode in ('freeze','create','verify') and __version__=='1.3.0'
    guard(mode)
    if mode!='freeze':
        with isolated() as e:doc=create(e)
        if mode=='create':save(MAP,doc)
        assert doc==load(MAP)
        print('PASS orthogonal NLE',len(doc['fixtures']),len(doc['rejections']))
