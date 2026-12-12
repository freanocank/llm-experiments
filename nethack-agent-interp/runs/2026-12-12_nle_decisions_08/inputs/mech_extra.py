"""Complete the post-hoc same-layer control screen, then test the preselected site on fresh starts."""
from mech import *
from mech_design import PLAN,verify
EXTRA=O/'mech_extra.jsonl'
NEW=O/'mech_new.jsonl'
NEWV=O/'mech_new_vectors.npz'
def history():
    observed=lines(SCREEN)+lines(TRIALS)
    return {(z['id'],z['recipient'],z['donor'],z['site']):z for z in observed if z['layer']==20 and z['site'] in HEADS}
def head_jobs():
    for e in ARMS[1:]:
        for a,b in ((e,'base'),('base',e)):
            for k in HEADS:yield a,b,20,k
def old():
    ts,data=source();prev=history()
    for i,z in data.items():
        jobs=[(a,b,l,k) for a,b,l,k in head_jobs() if (i,a,b,k) not in prev]
        if jobs:yield i,z,ARMS,jobs
def new():
    import study
    study.lock('verify')
    src=lines(study.DATA)
    assert len(src)==192
    for r,(t,st,order,sequence) in zip(src,study.design(),strict=True):
        assert (r['id'],r['style'],r['order'],r['sequence'])==(t['id'],st,order,sequence)
        if order!='yx' or not study.main_axis(t):continue
        for a in ARMS:study.validate(study.prompt(t,st,order,a),r[a])
        assert study.check_ids(t,order,{a:r[a]['input_ids'] for a in ARMS})==319
        jobs=[(a,a,24,'residual') for a in ('base','same')]
        for a,b in [('same','base'),('base','same')]:
            jobs.extend((a,b,l,'residual') for l in (24,32))
            jobs.extend((a,b,20,k) for k in HEADS)
        yield t['id']+'_'+st,r,('base','same'),jobs
def files(mode):
    ps=[PLAN,I/'mech_extra.py',PICK,TRIALS,SCREEN,VECTORS]
    if mode=='new':ps.extend([O/'study_lock.json',O/'choices.jsonl'])
    return {p.name:sha(p) for p in ps}
def run(mode):
    verify('verify')
    lock=O/('mech_'+mode+'_lock.json')
    h=files(mode)
    oldset=mode=='extra'
    target=EXTRA if oldset else NEW
    assert not target.exists() and (oldset or not NEWV.exists())
    if not lock.exists():save(lock,dict(utc=now(),hashes=h))
    assert read(lock)['hashes']==h
    jobs=list(old() if oldset else new())
    assert len(jobs)==(29 if oldset else 48)
    bank={}
    with Replay() as m,target.open('x') as out:
        for i,r,arms,specs in jobs:
            print(now(),i,len(specs),flush=True)
            state={};donor={}
            for a in arms:
                state[a],donor[a]=m.base(r[a])
                for l,k in [(20,'heads'),(24,'residual'),(32,'residual')]:
                    bank[path(i,a,l,k)]=bits(donor[a][l,k])
            for a,b,l,k in specs:
                z=m.run(state[a],donor[b],[(l,k)])
                assert z['events']==[dict(layer=l,site=k,before=fingerprint(vec(bank,i,a,l,k)),after=fingerprint(vec(bank,i,b,l,k)))]
                if a==b or l==32:assert all(z[q]==r[b][q] for q in ('action','logits','top','top_id'))
                write(out,dict(id=i,recipient=a,donor=b,layer=l,site=k,**z))
            del state,donor
    if oldset:
        with np.load(VECTORS,allow_pickle=False) as data:
            assert all(np.array_equal(v,data[k]) for k,v in bank.items())
    else:
        with NEWV.open('xb') as out:np.savez_compressed(out,**bank)
    print('PASS',mode,len(lines(target)),'additional interventions')
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('extra','new')
    run(sys.argv[1])
