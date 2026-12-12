"""Exploratory cross-model check after the 4B mirrored results were observed.

Replicate all 144 local dsh requests, using Qwen2.5's JSON O18 grammar.
The 24 starts are shared with 4B. Equal text does not imply equal tokenization.
The orientation and order subgroups are descriptive, not independent tests.
"""
import sys,json,time,platform
from collections import Counter
from datetime import datetime,timezone
from contextlib import ExitStack
import contrast as c
import replica as rep
import calibration as cal
from policy import I,O,Harness,lines,write,sha
from wild_design import load,save,key
K=O/'generalize_lock.json'
S=O/'generalize.json'
TAGS=('1.5B','7B')
def path(tag):
    return O/('generalize_'+rep.SPECS[tag][0]+'.jsonl')

def jobs():
    seen=set()
    for (t,p,sequence),r in zip(c.design(),lines(c.RAW),strict=True):
        assert (r['id'],r['sequence'])==(t['id'],sequence)
        for arm in sequence:
            q=p[arm]
            assert q not in seen
            seen.add(q)
            z=r[arm]
            c.validate(q,z)
            assert rep.qargs(q)=={k:z[k] for k in rep.KEYS}
            yield t,arm,q,z
    assert len(seen)==144

def lock(new=False):
    c.acquire('verify')
    assert c.report()==load(c.SUMMARY)
    inputs=[I/n for n in ('generalize.py','contrast.py','contrast_plan.md','calibration.py','replica.py',
                          'policy.py','dsh.mjs','study.py','wild_design.py','config.json')]
    inputs+=[c.LOCK,c.RAW,c.SUMMARY,c.MAP,O/'contrast_map_lock.json',O/'study_lock.json']
    info=dict(files={p.name:sha(p) for p in inputs},weights={rep.model_id(t):rep.PINS[t] for t in TAGS},
              recipe={t:dict(dtype=rep.SPECS[t][1],device='MPS',prefix=rep.PREFIX,directions=rep.TOKENS,
                  attention='sdpa',batch_size=1) for t in TAGS},
              requests=[(t['id'],a,key([q,z['messages'],z['tools']])) for t,a,q,z in jobs()])
    info=json.loads(json.dumps(info))
    if new and not K.exists():
        assert not S.exists() and not any(path(t).exists() for t in TAGS)
        save(K,dict(utc=datetime.now(timezone.utc).isoformat(),phase='Exploratory after 4B mirrored observations. Both Qwen2.5 variants use the same maps and requests. No new confirmatory tests.',inputs=info))
    assert load(K)['inputs']==info

def validate(tag,job,row,tok):
    t,a,q,ref=job
    z=row['answer']
    assert row==dict(id=t['id'],tag=tag,condition=a,first=t['first'],answer=z)
    assert all(z[k]==ref[k] for k in ('messages','tools'))
    # Inject only labels for the Study 08 receipt validator. No changes to messages.
    rec=dict(z,id=t['id'],style=rep.STYLE,order=t['first'],arm=a,model=rep.model_id(tag))
    rep.check_one(tag,(t['id'],t['first'],a,q),rec,tok)
    return z

def process(tag,go=False,full=False):
    dest=path(tag)
    if dest.exists() and dest.stat().st_size:
        assert dest.read_bytes().endswith(b'\n'),'Preserve truncated receipt for recovery'
    rows=lines(dest) if dest.exists() else []
    tasks=list(jobs())
    assert len(rows)<=len(tasks)==144 and (go or len(rows)==144)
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
    assert len(answers)==24 and len(lines(dest))==144
    return answers

def report(tag,answers):
    groups={}
    for arm in ('edit','same'):
        detail=[c.detail(t,answers[t['id']],arm) for t,_,_ in c.design()]
        subsets={'all':detail,'untied':[v for v in detail if not v['tie']]}
        subsets.update({h:[v for v in detail if v[k]==h] for k,hs in (('axis',('NS','EW')),('first',('target','legend'))) for h in hs})
        subsets.update({u+'_'+v:[r for r in detail if (r['axis'],r['first'])==(u,v)]
                        for u in ('NS','EW') for v in ('target','legend')})
        assert all(len(subsets[k])==12 for k in ('NS','EW','target','legend'))
        assert all(len(subsets[u+'_'+v])==6 for u in ('NS','EW') for v in ('target','legend'))
        groups[arm]=dict(groups={k:c.summarize(v) for k,v in subsets.items()},rows=detail)
    zs=[z for r in answers.values() for z in r.values()]
    return dict(model=rep.model_id(tag),n=len(zs),actions=dict(Counter(z['action'] for z in zs)),
                ties=sum(c.tie(z) for z in zs),outside=sum(z['top_id'] not in rep.TOKENS.values() for z in zs),
                prompt_lengths=sorted([z['prompt_length'] for z in zs]),**groups)

def combine(full):
    data={tag:process(tag,full=full) for tag in TAGS}
    assert all(z['input_ids']==data['7B'][i][a]['input_ids'] and z['rendered']==data['7B'][i][a]['rendered']
               for i,r in data['1.5B'].items() for a,z in r.items())
    return dict(files={p.name:sha(p) for p in [K]+list(map(path,TAGS))},
                study='Exploratory, same 24 starts. Statistics mirror contrast.json. Tie decisions use the native Qwen2.5 candidate IDs and the actual dsh receipts.',
                models={tag:report(tag,data[tag]) for tag in TAGS})

if __name__=='__main__':
    assert __debug__ and len(sys.argv)==2
    mode=sys.argv[1]
    assert mode in ('freeze','verify','create','full')+TAGS
    lock(mode=='freeze')
    if mode in TAGS:
        z=report(mode,process(mode,go=True))
        for arm in ('edit','same'):print(mode,arm,z[arm]['groups']['all'])
    elif mode!='freeze':
        doc=combine(mode=='full')
        if mode=='create' and not S.exists():save(S,doc)
        assert load(S)==doc
        for tag,z in doc['models'].items():
            for arm in ('edit','same'):print(tag,arm,z[arm]['groups']['all'])
    print('PASS generalize',mode)
