"""Study 08. Post-hoc O16 interventions on the archived Study 07 prompts."""
import datetime,sys,json
from pathlib import Path
import numpy as np
from policy import I,O,PREFIX,DIR,lines,write,sha,choose
from localize import Replay,bits,fingerprint
PRIOR=I.parents[1]/'2026-12-12_nle_context_07'
SOURCES=('outputs/order_calls.jsonl','outputs/wild_seeds.json')
MANIFEST=PRIOR/'run-manifest.json'
LOCK=O/'mech_lock.json'
SCREEN=O/'mech_screen.jsonl'
PICK=O/'mech_pick.json'
TRIALS=O/'mech_trials.jsonl'
VECTORS=O/'mech_vectors.npz'
ARMS=('base','edit','same')
LAYERS=tuple(range(4,32,4))
HEADS=tuple('h%02d'%i for i in range(1,17))
KINDS=('residual','attn','mlp','head')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):return json.loads(p.read_bytes())
def save(p,obj):
    with p.open('x') as f:json.dump(obj,f,indent=2,ensure_ascii=False,allow_nan=False)
def check(mode):
    assert sha(MANIFEST)=='7f7c252579e8c0210ced2b845b5ab2cd1eba6843a3944c765f39c66cc1915607'
    manifest=read(MANIFEST)
    assert manifest['status']=='complete' and manifest['validation_status']=='passed'
    files=[I/k for k in ['config.json','policy.py','localize.py','mech_plan.md','mech.py']]
    for prev in (*SOURCES,'inputs/policy.py','inputs/localize.py','inputs/config.json'):
        p=PRIOR/prev if prev in SOURCES else I/Path(prev).name
        digest=next(r['sha256'] for r in manifest['inputs']+manifest['outputs'] if r['path'].endswith('/'+PRIOR.name+'/'+prev))
        assert sha(p)==digest
    files+=[MANIFEST]+[PRIOR/f for f in SOURCES]
    h={str(p.relative_to(I.parents[1])):sha(p) for p in files}
    if mode=='freeze':
        assert not any(p.exists() for p in (SCREEN,PICK,TRIALS,VECTORS))
        save(LOCK,dict(utc=now(),files=h))
    assert read(LOCK)['files']==h
def source():
    ts=read(PRIOR/SOURCES[1])['fixtures']
    tasks={t['id']:t for t in ts[12:] if t['axis'] in ('north','south')}
    data={r['id']:r for r in lines(PRIOR/SOURCES[0]) if r['id'] in tasks}
    assert len(data)==len(tasks)==30
    for i,r in data.items():
        t=tasks[i];g=t['axis']
        for a in DIR:assert len(t['reference'][a]['path'])==t['distance']+2*(a!=g)
        for a,idx in zip(ARMS,[[],[319],[319,322]],strict=True):
            z=r[a]
            assert z['prefix_ids']==PREFIX and choose(z['logits'])==z['action']
            assert z['agent']==dict(type='result',requested=1,actions=[z['action']])
            assert len(z['input_ids'])==623
            assert [j for j,(u,v) in enumerate(zip(z['input_ids'],r['base']['input_ids'],strict=True),1) if u!=v]==idx
        if i in ('c25','c37'):
            assert g=='south' and t['distance']==2 and gap(r['base'],g)>0 and all(gap(r[a],g)<0 for a in ARMS[1:])
    return tasks,data
def gap(row,g):
    z=row['logits']
    return z[g]-max(x for k,x in z.items() if k!=g)
def path(i,a,l,k):return f'{i}_{a}_{l}_{k}'
def vec(bank,i,a,l,k):
    if k.startswith('h'):
        h=int(k[1:])-1
        return bank[path(i,a,l,'heads')][256*h:256*h+256]
    return bank[path(i,a,l,k)]
def floatbits(v):return (v.astype('<u4')<<16).view('<f4').astype('float64')
def diffnorm(bank,i,x,y,l,k):
    u,v=[floatbits(vec(bank,i,a,l,k)) for a in (x,y)]
    return float(np.sqrt(((u-v)**2).sum()))
def screenjobs():
    for l in LAYERS:
        for k in (*KINDS[:3],*HEADS):
            for a,b in [('edit','base'),('base','edit')]:
                yield a,b,l,k
def select(rows,r,bank):
    g='south'
    scores={}
    for z in rows:
        a,b,l,k=z['recipient'],z['donor'],z['layer'],z['site']
        delta=(gap(z,g)-gap(r[a],g))*(1 if b=='base' else -1)
        scores.setdefault((l,k),[]).append(delta)
    assert len(scores)==133 and all(len(v)==2 for v in scores.values())
    chosen={}
    for kind in KINDS:
        keys=[p for p in scores if p[1]==kind or (kind=='head' and p[1] in HEADS)]
        l,k=min(keys,key=lambda p:(-min(scores[p]),-sum(scores[p]),p))
        chosen[kind]=[l,k]
    l,k=chosen['head']
    norm={h:diffnorm(bank,'c25','edit','base',l,h) for h in HEADS}
    other=min((h for h in HEADS if h!=k),key=lambda h:(abs(norm[h]-norm[k]),h))
    chosen['control']=[l,other]
    return dict(chosen=chosen,norm=norm,c25_scores={j:scores[tuple(p)] for j,p in chosen.items()},screen=sha(SCREEN))
def jobs(i,chosen):
    for a in ARMS:yield a,a,24,'residual'
    for e in ARMS[1:]:
        for a,b in ((e,'base'),('base',e)):
            yield a,b,32,'residual'
            if i=='c25' and e=='edit':continue
            for l,k in chosen.values():yield a,b,l,k
            if i=='c37':
                l,h=chosen['head']
                for k in HEADS:
                    if k not in (h,chosen['control'][1]):yield a,b,l,k
def acquire():
    assert not any(p.exists() for p in (SCREEN,PICK,TRIALS,VECTORS))
    ts,data=source()
    bank={}
    with Replay() as m,TRIALS.open('x') as out:
        for i in ['c25','c37']+[s for s in data if s not in ('c25','c37')]:
            print(now(),i,'start',flush=True)
            r=data[i];state={};donors={}
            for a in ARMS:
                state[a],donors[a]=m.base(r[a])
                for (l,k),x in donors[a].items():bank[path(i,a,l,k)]=bits(x)
            def run(a,b,l,k):
                z=m.run(state[a],donors[b],[(l,k)])
                assert z['events']==[dict(layer=l,site=k,before=fingerprint(vec(bank,i,a,l,k)),after=fingerprint(vec(bank,i,b,l,k)))]
                if l==32 or a==b:assert all(z[j]==r[b][j] for j in ['logits','top_id','action','top'])
                return dict(id=i,recipient=a,donor=b,layer=l,site=k,**z)
            if i=='c25':
                with SCREEN.open('x') as s:
                    for j,job in enumerate(screenjobs(),1):
                        write(s,run(*job))
                        if j%38==0:print(now(),'screen',j,flush=True)
                picks=select(lines(SCREEN),r,bank)
                save(PICK,dict(utc=now(),result=picks))
                print(now(),'picked',picks['chosen'],flush=True)
            for job in jobs(i,picks['chosen']):write(out,run(*job))
            del state,donors
    with VECTORS.open('xb') as f:np.savez_compressed(f,**bank)
    print(now(),len(bank),'BF16 vectors',len(lines(SCREEN)),len(lines(TRIALS)),'swaps')
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in ('freeze','run')
    mode=sys.argv[1]
    check(mode);source()
    if mode=='run':acquire()
    print('PASS mech',mode)
