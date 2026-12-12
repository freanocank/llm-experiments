"""Fixed-size follow-up. Same screening algorithm with an expanded duplicate list."""
import sys,json,datetime
from wild_design import *
from wild_engine import isolated,CFG,boot,replay,__version__
TASKS=[(a,d) for d in [2,3,4] for a in ('north','south')]*4
SEED=9030000
def candidates(e):
    from wild_design import PREV,P5,P6,P7,bare
    seen={key(x) for src in (PREV,P5,P6,P7,O/"wild_seeds.json") for t in load(src)['fixtures'] for x in (t['initial']['screen'],visible(t,t['initial']),bare(visible(t,t['initial'])))}
    seen.update(key(x) for z in load(O/'contrast_seeds.json')['fixtures'] for x in
        (z['initial']['screen'],bare(visible(dict(z,goal=[-1,-1]),z['initial']))))
    tasks=[]; skipped=[]; seed=SEED
    for idx,(d,n) in enumerate(TASKS):
        while True:
            assert seed<SEED+100000
            k=seed; seed+=1
            s=boot(e,k);start=position(s);g=s['screen']
            goal=[a+n*b for a,b in zip(start,D[d])]
            t=dict(id=f'h{idx:02d}',seed=k,initial=s,start=list(start),goal=goal,axis=d,distance=n,prefix=[d,OPPOSITE[d]])
            crop=visible(t,s);reason=None
            if not s['normal'] or s['terminal'] or any(s['misc']) or s['blstats'][12]!=1:reason='not_ready'
            elif set(''.join(g))-set(' .@|-+') or ''.join(g).count('@')!=1:reason='symbols'
            elif any(walk(g,start,a)!='.' for a in D):reason='neighbor'
            elif not (0<=goal[0]<79 and 0<=goal[1]<21 and g[goal[1]][goal[0]]=='.'):reason='target'
            elif key(g) in seen or key(crop) in seen or key(bare(crop)) in seen:reason='duplicate'
            elif len(shortest(s,goal))!=n:reason='distance'
            else:
                ep=replay(e,t,t['prefix'],True)
                if ep['status']!='active' or ep['steps'][-1]['position']!=list(start) or ep['steps'][-1]['frame']['screen']!=g or not all(z['moved'] for z in ep['steps']):reason='prefix'
                else:
                    t['observed']=[z['position'] for z in ep['steps']]
                    t['reference']={}
                    for a in D:
                        seq=t['prefix']+[a]
                        ep1=replay(e,t,seq,True)
                        if ep1['status']!='active' or not ep1['steps'][-1]['moved']:
                            reason='first';break
                        steps=shortest(ep1['steps'][-1]['frame'],goal)
                        if len(steps)+1!=n+2*int(a!=d):
                            reason='route';break
                        ep2=replay(e,t,seq+steps,True)
                        if ep2['status']!='goal' or ep2['steps'][:3]!=ep1['steps']:
                            reason='follow';break
                        t['reference'][a]=dict(path=[a]+steps,hashes=[z['frame']['hash'] for z in ep2['steps']],positions=[z['position'] for z in ep2['steps']])
            if reason:
                skipped.append(dict(seed=k,slot=idx,initial=s['hash'],reason=reason))
                continue
            seen.update([key(g),key(crop),key(bare(crop))])
            tasks.append(t)
            print('candidate',idx,k,flush=True,file=sys.stderr)
            break
    return dict(config=CFG,nle=__version__,fixtures=tasks,rejections=skipped)

if __name__=='__main__':
    mode=sys.argv[1]
    assert mode in ('freeze','create','verify') and __debug__ and __version__=='1.3.0'
    check()
    L=O/'follow_map_lock.json';F=O/'follow_seeds.json'
    files={p.name:sha(p) for p in [I/'follow_engine.py',I/'follow_plan.md',I/'study.py',O/'primary.json',O/'wild_seeds.json',O/'contrast_seeds.json',O/'wild_lock.json']}
    if mode=='freeze':
        assert not F.exists()
        save(L,dict(files=files,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
    assert load(L)['files']==files
    if mode!='freeze':
        with isolated() as e:doc=candidates(e)
        if mode=='create':save(F,doc)
        assert load(F)==json.loads(json.dumps(doc))
        print('PASS follow-up NLE',len(doc['fixtures']),len(doc['rejections']))
