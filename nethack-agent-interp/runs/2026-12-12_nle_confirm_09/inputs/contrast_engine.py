"""Separate NLE starts with mirrored target labels, at fixed two-key distance."""
import sys
from wild_engine import isolated,replay,boot,position,__version__
from wild_design import *
from collections import Counter
LOCK=O/'contrast_map_lock.json'
MAP=O/'contrast_seeds.json'
START=9141000
def guard(mode):
    check()
    h={q.name:sha(q) for q in [I/'contrast_engine.py',I/'plan.md',O/'wild_lock.json']}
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
def create(e):
    tags=[(axis,first) for _ in range(3) for first in ('target','legend') for axis in D]
    seen={key(x) for src in (PREV,P5,P6,P7,P8/'outputs/wild_seeds.json',P8/'outputs/follow_seeds.json') for t in load(src)['fixtures'] for x in (t['initial']['screen'],bare(visible(t,t['initial'])))}
    for t in load(P8/'outputs/contrast_seeds.json')['fixtures']:
        seen.update([key(t['initial']['screen']),key(bare(visible(dict(t,goal=[-1,-1]),t['initial'])))])
    tasks=[];skips=[];seed=START
    for j,(axis,first) in enumerate(tags):
        while True:
            k=seed;seed+=1
            assert seed<START+100000
            s=boot(e,k);pos=position(s);g=s['screen']
            if not s['normal'] or s['terminal'] or any(s['misc']) or s['blstats'][12]!=1:why='not_ready'
            elif set(''.join(g))-set(' .@|-+') or ''.join(g).count('@')!=1:why='symbols'
            elif any(walk(g,pos,a)!='.' for a in D):why='neighbor'
            elif any(cell(g,step(step(pos,a),a))!='.' for a in (axis,OPPOSITE[axis])):why='endpoints'
            else:
                meta=dict(id=f'v{j:02d}',seed=k,start=list(pos),initial=s,axis=axis,first=first,targets={})
                crop=bare(visible(dict(start=pos,goal=[-1,-1]),s))
                if key(g) in seen or key(crop) in seen:why='duplicate'
                else:
                    for label,a in [('A',axis),('B',OPPOSITE[axis])]:
                        goal=list(step(step(pos,a),a))
                        task=dict(meta,axis=a,goal=goal)
                        refs={b:branch(e,task,b) for b in D}
                        if not all(refs.values()):break
                        meta['targets'][label]=dict(axis=a,goal=goal,refs=refs)
                    if len(meta['targets'])==2:
                        seen.update((key(g),key(crop)))
                        tasks.append(meta)
                        print(j,k,flush=True)
                        break
                    why='routes'
            skips.append(dict(seed=k,slot=j,reason=why,initial=s['hash']))
    return dict(nle=__version__,fixtures=tasks,rejections=skips)
if __name__=='__main__':
    mode=sys.argv[1]
    assert __debug__ and mode in ('freeze','create','verify') and __version__=='1.3.0'
    guard(mode)
    if mode!='freeze':
        with isolated() as e:doc=create(e)
        if mode=='create':save(MAP,doc)
        assert doc==load(MAP)
        print('PASS mirrored NLE',len(doc['fixtures']),len(doc['rejections']))
