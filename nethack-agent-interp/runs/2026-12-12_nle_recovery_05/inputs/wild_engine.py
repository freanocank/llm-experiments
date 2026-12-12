"""Independent NLE processes. Natural seeds and no access to NLE's hidden dungeon state."""
import sys,os,json,tempfile,hashlib
from pathlib import Path
from contextlib import contextmanager
from nle import nethack,__version__
from nle.nethack.nethack import NETHACKOPTIONS
from wild_design import O,D,TASKS,SEED,key,sha,save,load,check,position,visible,walk,shortest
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
    from wild_design import PREV
    seen={key(x) for t in load(PREV)['fixtures'] for x in (t['initial']['screen'],visible(t,t['initial']))}
    tasks=[]
    skipped=[]
    seed=SEED
    for idx,(offset,bump) in enumerate(TASKS):
        while True:
            assert seed<SEED+20000
            k=seed
            seed+=1
            s=boot(e,k)
            start=position(s)
            target=tuple(a+b for a,b in zip(start,offset))
            t=dict(id=f'w{idx:02d}',seed=k,initial=s,start=list(start),goal=list(target),bump=bump)
            g=s['screen']
            cells=set(''.join(g))
            crop=visible(t,s)
            reason=None
            if not s['normal'] or s['terminal'] or any(s['misc']) or s['blstats'][12]!=1:reason='not_ready'
            elif cells-set(' .@|-+') or ''.join(g).count('@')!=1:reason='other_visible_symbols'
            elif walk(g,start,bump) not in ('|','-'):reason='no_requested_wall'
            elif any(walk(g,start,d)!='.' for d in D if d!=bump):reason='other_neighbour_not_floor'
            elif not (0<=target[0]<79 and 0<=target[1]<21 and g[target[1]][target[0]]=='.'):reason='goal_not_floor'
            elif key(g) in seen or key(crop) in seen:reason='duplicate'
            elif len(shortest(s,target))!=4:reason='not_four_steps'
            else:
                collisions=replay(e,t,[bump,bump],True)
                if collisions['status']!='active' or any(r['moved'] or visible(t,r['frame'])!=crop for r in collisions['steps']):reason='bump_not_matched'
                else:
                    ref=replay(e,t,shortest(s,target),True)
                    if ref['status']!='goal':reason='reference_failed'
            if reason:
                skipped.append(dict(seed=k,slot=idx,initial=s['hash'],reason=reason))
                continue
            seen.update([key(g),key(crop)])
            tasks.append(t)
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
        if mode=='verify':
            from wild_design import records
            tasks={t['id']:t for t in doc['fixtures']}
            for f in ['base','routes','patch_routes']:
                for r in records(O/(f+'.jsonl')):
                    assert replay(env,tasks[r['id']],r['actions'])==r['episode']
                print('PASS native',f)
if __name__=='__main__':
    assert sys.argv[1:] in (['create'],['serve'],['verify'])
    main(sys.argv[1])
