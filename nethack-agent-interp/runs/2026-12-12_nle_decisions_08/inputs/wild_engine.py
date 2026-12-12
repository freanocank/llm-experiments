"""Independent NLE processes. Natural seeds and no access to NLE's hidden dungeon state."""
import sys,os,json,tempfile,hashlib
from pathlib import Path
from contextlib import contextmanager
from nle import nethack,__version__
from nle.nethack.nethack import NETHACKOPTIONS
from wild_design import O,D,OPPOSITE,TASKS,SEED,key,sha,save,load,check,position,visible,walk,shortest
CFG=dict(playername='Agent-val-dwa-law-fem',ttyrec=None,fix_moon_phase=True,
         spawn_monsters=False,options=NETHACKOPTIONS+('pettype:none',),
         observation_keys=('chars','blstats','message','misc'))
KEYS=dict(zip(D,'kljh',strict=True))
@contextmanager
def isolated():
    old=Path.cwd()
    with tempfile.TemporaryDirectory(prefix='wild-lab-') as tmp:
        os.chdir(tmp)
        try:
            e=nethack.Nethack(**CFG)
            try:yield e
            finally:e.close()
        finally:os.chdir(old)
def snapshot(env,o,done=False):
    c,b,m,v=o
    assert c.shape==(21,79)
    s=dict(screen=[r.tobytes().decode('latin1') for r in c],blstats=b.tolist(),
           message=m.tobytes().split(b'\0',1)[0].decode('latin1'),misc=v.tolist(),
           normal=bool(env.in_normal_game()),terminal=bool(done))
    s['hash']=key(s)
    return s
def boot(env,k):
    env.set_initial_seeds(k,k+1000000,False)
    obs=env.reset()
    assert tuple(env.get_current_seeds()[:3])==(k,k+1000000,False)
    return snapshot(env,obs)
def replay(env,t,actions,screening=False):
    assert len(actions)<=8 and all(d in D for d in actions)
    s=boot(env,t['seed'])
    assert t['initial']==s
    log=[]
    status='active'
    for d in actions:
        if screening and status!='active':break
        assert status=='active'
        old=position(s)
        o,z=env.step(ord(KEYS[d]))
        s=snapshot(env,o,z)
        p=position(s)
        if z:status='terminal'
        elif any(s['misc']) or not s['normal']:status='prompt'
        elif s['blstats'][12]!=1:status='depth'
        elif list(p)==t['goal']:status='goal'
        else:status='active'
        log.append(dict(direction=d,key=KEYS[d],origin=list(old),position=list(p),moved=p!=old,frame=s))
    if status=='active' and len(actions)==8:status='budget'
    return dict(id=t['id'],seed=t['seed'],steps=log,status=status)
def candidates(e):
    from wild_design import PREV,P5,P6,P7,bare
    seen={key(x) for src in (PREV,P5,P6,P7) for t in load(src)['fixtures'] for x in (t['initial']['screen'],visible(t,t['initial']),bare(visible(t,t['initial'])))}
    tasks=[]; skipped=[]; seed=SEED
    for idx,(d,n) in enumerate(TASKS):
        while True:
            assert seed<SEED+100000
            k=seed; seed+=1
            s=boot(e,k);start=position(s);g=s['screen']
            goal=[a+n*b for a,b in zip(start,D[d])]
            t=dict(id=f's{idx:02d}',seed=k,initial=s,start=list(start),goal=goal,axis=d,distance=n,prefix=[d,OPPOSITE[d]])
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
def serve(e,tasks):
    for line in sys.stdin:
        req=json.loads(line)
        print(json.dumps(replay(e,tasks[req['id']],req['actions']),separators=(',',':')),flush=True)
def main(mode):
    assert __version__=='1.3.0' and __debug__
    check()
    path=O/'wild_seeds.json'
    with isolated() as env:
        if mode=='serve':
            return serve(env,{t['id']:t for t in load(path)['fixtures']})
        doc=candidates(env)
        if mode=='create':save(path,doc)
        assert json.loads(json.dumps(doc))==load(path)
        print('PASS seeds',len(doc['fixtures']),[t['seed'] for t in doc['fixtures']],len(doc['rejections']),'rejections')
if __name__=='__main__':
    assert sys.argv[1:] in (['create'],['serve'],['verify'])
    main(sys.argv[1])
