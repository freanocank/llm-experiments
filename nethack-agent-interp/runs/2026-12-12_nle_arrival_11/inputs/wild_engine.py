"""Independent NLE processes. Natural seeds and no access to NLE's hidden dungeon state."""
import sys,os,json,tempfile,hashlib
from pathlib import Path
from contextlib import contextmanager
from nle import nethack,__version__
from nle.nethack.nethack import NETHACKOPTIONS
from wild_design import D,key,position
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
