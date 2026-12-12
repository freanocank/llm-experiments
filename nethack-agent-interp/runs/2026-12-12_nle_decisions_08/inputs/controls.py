"""Post-hoc extension of the no-axis and neutral-statement conditions to local Qwen2.5.
Same messages and tools. Equal token length is guaranteed for 4B only.
"""
import sys,json,time,platform
from collections import Counter
from datetime import datetime,timezone
from contextlib import ExitStack
import contrast as c
import neutral as n
import replica as rep
import calibration as cal
import generalize as gen
from generalize import validate,TAGS
from policy import I,O,Harness,lines,write,sha
from wild_design import load,save,key
K=O/'controls_lock.json'
S=O/'controls.json'
def path(tag):
    return O/('controls_'+rep.SPECS[tag][0]+'.jsonl')
def jobs():
    for (t,qs,seq),r in zip(n.jobs(),lines(n.F),strict=True):
        assert (t['id'],seq)==(r['id'],r['sequence'])
        for arm in seq:
            c.validate(qs[arm],r[arm])
            yield t,arm,qs[arm],r[arm]
def lock(mode):
    n.work('verify')
    assert n.compute()==load(n.P)
    gen.lock(False)
    inp={p.name:sha(p) for p in (K.parent/'generalize_lock.json',n.F,n.P,n.K,I/'controls.py',I/'neutral.py',I/'generalize.py')}
    if mode=='freeze':
        assert not any(path(t).exists() for t in TAGS)
        save(K,dict(files=inp,utc=datetime.now(timezone.utc).isoformat(),note='After 4B calibration and ablation; same maps, two extra prompt types, no new primary tests.'))
    assert load(K)['files']==inp
def process(tag,go=False,full=False):
    dest=path(tag)
    if dest.exists() and dest.stat().st_size:
        assert dest.read_bytes().endswith(b'\n'),'Preserve truncated receipt for recovery'
    rows=lines(dest) if dest.exists() else []
    tasks=list(jobs())
    assert len(rows)<=len(tasks)==96 and (go or len(rows)==96)
    if full:
        assert rep.local_files(tag)==rep.PINS[tag]
    tok=rep.tok_for(tag) if full or go else None
    answers={}
    started=time.monotonic()
    with ExitStack() as stack:
        for j,job in enumerate(tasks):
            t,a,q,ref=job
            if j<len(rows):
                z=validate(tag,job,rows[j],tok)
            else:
                assert go
                if j==len(rows):
                    print(tag,'resume after',j,'verified rows',flush=True)
                    model,ctx=cal.model_for(tag)
                    import torch,transformers
                    print(platform.python_version(),torch.__version__,transformers.__version__,flush=True)
                    stack.enter_context(ctx)
                    agent=stack.enter_context(Harness())
                    stream=stack.enter_context(dest.open('a'))
                z=agent.proposal(q,model)
                row=dict(id=t['id'],tag=tag,condition=a,first=t['first'],answer=z)
                validate(tag,job,row,tok)
                write(stream,row)
                if (j+1)%6==0 or j==len(rows):
                    print(tag,j+1,t['id'],round(time.monotonic()-started,1),flush=True)
            answers.setdefault(t['id'],{})[a]=z
    assert len(answers)==24 and len(lines(dest))==96
    return answers
def abstract(tag,full):
    if tag=='4B':
        data={j['id']:j for j in lines(n.F)}
        base={j['id']:j for j in lines(c.RAW)}
    else:
        data=process(tag,full=full)
        base=gen.process(tag)
    ts=load(c.MAP)['fixtures']
    rows=[]
    for t in ts:
        i=t['id']
        by={**base[i],**data[i]}
        for label in 'AB':
            g=t['targets'][label]['axis']
            record=dict(id=i,label=label,goal=g,axis=c.axis(t),first=t['first'])
            for arm in ('base','edit','same','equal','drop'):
                z=by[label+'_'+arm]
                record[arm]=dict(action=z['action'],ok=g==z['action'],tie=c.tie(z),n=z.get('prompt_length',len(z['input_ids'])))
            rows.append(record)
    result={'rows':rows}
    for group in ('all','NS','EW'):
        sub=[r for r in rows if group=='all' or group==r['axis']]
        out=result[group]={}
        for arm in ('base','edit','same','equal','drop'):
            left=[r['base']['ok'] for r in sub];right=[r[arm]['ok'] for r in sub]
            out[arm]=dict(n=len(sub),correct=sum(right),both=sum(a and b for a,b in zip(right[::2],right[1::2])),
                switches=sum(sub[j][arm]['action']!=sub[j+1][arm]['action'] for j in range(0,len(sub),2)),
                same_length=sum(r['base']['n']==r[arm]['n'] for r in sub),
                lost=sum(a and not b for a,b in zip(left,right)),gained=sum(b and not a for a,b in zip(left,right)),
                tie=sum(r[arm]['tie'] for r in sub),strict_correct=sum(not r[arm]['tie'] and r[arm]['ok'] for r in sub),
                loose_upper_bound=sum(r[arm]["tie"] or r[arm]["ok"] for r in sub))
    return result
if __name__=='__main__':
    mode=sys.argv[1]
    assert __debug__ and mode in ('freeze','verify','create','full')+TAGS
    lock(mode)
    if mode in TAGS:process(mode,go=True)
    elif mode!='freeze':
        doc=dict(files={p.name:sha(p) for p in (K,gen.S,c.RAW,n.F,*map(path,TAGS),*map(gen.path,TAGS))},
                 models={tag:abstract(tag,mode=='full') for tag in ('4B',*TAGS)})
        if mode=='create':save(S,doc)
        assert load(S)==doc
        for tag,v in doc['models'].items():
            print(tag,{k:[t['correct'],t['both'],t['switches'],t['same_length']] for k,t in v['all'].items()})
    print('PASS calibration controls',mode)
