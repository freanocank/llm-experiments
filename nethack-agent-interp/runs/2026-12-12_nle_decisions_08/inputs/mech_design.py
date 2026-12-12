"""Lock Study 08 supplementary and held-out O16 predictions before inspecting new responses."""
from mech import I,O,sha,PICK,LOCK,check,save,read,now,sys
PLAN=O/'mech_holdout_lock.json'
def verify(mode):
    check('verify')
    chosen=read(PICK)['result']['chosen']
    assert chosen['head']==[20,'h12'] and chosen['control']==[20,'h16'] and chosen['residual']==[24,'residual']
    h={p.name:sha(p) for p in [LOCK,PICK,I/'mech_design.py',I/'mech_holdout.md',I/'study.py']}
    if mode=='freeze':save(PLAN,dict(utc=now(),hashes=h))
    assert read(PLAN)['hashes']==h
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('freeze','verify')
    verify(sys.argv[1]); print('PASS holdout plan',sys.argv[1])
