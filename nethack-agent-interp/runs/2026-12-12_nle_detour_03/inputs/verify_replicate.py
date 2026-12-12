"""Held-out family readouts and independent offline replication audit.

For 1.5B and 7B, --tokenizer additionally verifies local model files and re-renders
all four complete tool calls. For 4B the main run owns tokenization and model audit.
--create writes one summary. Otherwise compare the archived results.
"""
import os
for env in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[env]='1'
import argparse
import json
import hashlib
import math
import numpy as np
import replicate as r

CONFIG=json.loads((r.ROOT/'inputs/config.json').read_bytes())
DIRS=tuple(sorted(r.TOKENS,key=r.TOKENS.get))
OPP=dict(north='south',east='west',south='north',west='east')
FAMILIES=tuple(f't{j:02d}' for j in range(32))
EPS=1e-10
REPS=199
SEED=121203
METHOD={
 'scope':'Exploratory. 32 test families. Direct displays are behavior controls only. All three independent prediction problems use the same 128 detour displays.',
 'labels':['goal','optimal','action'],
 'features':'Output residual at the last position of the forced tool-call prefix, before the direction token. Train-only centering. Length is the pre-prefix prompt token count.',
 'model':'Separate linear least-squares ridge predictions of the four one-hot classes with unpenalized class intercept. Sum loss, lambda=mean squared norm of a centered training vector. If zero, use intercept only.',
 'folds':'floor(family number/2) mod 4. 24 training families, eight held out per fold, two target axes in each split. No test centering, selection or tuning.',
 'control':'199 independent within-family label shuffles, applied only to training data. Same permutations across models and labels. Family class counts and axis retained. Exceedances are descriptive, not p-values.',
 'seed':SEED,'permutations':REPS,'class_order':list(DIRS),'readout_tie_atol':EPS,
 'axis_diagnostic':'The two-choice score comparison is restricted to the axis of the true label. This uses oracle axis information. Four-choice top1 is the primary readout.',
 'pairs':'64 pairs hold goal fixed, changing optimal first step. A second set of 64 holds optimal fixed, changing goal. Signed margin compares the requested label against its opposite. Pairs share rows.',
 'limitations':'Readout success does not identify causal use, planning or a circuit. Action labels can be imbalanced or constant. Native templates, precision and model families differ. This is not a size effect or a new game.'
}

def source():
    rows=r.lines(r.OUT/'test.jsonl')
    assert len(rows)==len({q['id'] for q in rows})==192
    expected=set()
    for j,i in enumerate(FAMILIES):
        a,b=('north','south'),('east','west')
        if j%2:a,b=b,a
        for g in a:
            for d in (g,*b):expected.add((i,g,d,'direct' if d==g else 'detour'))
    assert {(q['family'],q['goal'],q['optimal'],q['condition']) for q in rows}==expected
    for q in rows:
        assert q['id']=='_'.join(q[k] for k in ('family','goal','optimal'))
        assert q['tools']==[dict(type='function',function=CONFIG['tool_schema'])]
        assert [m['role'] for m in q['messages']]==['system','user']
    return sorted(rows,key=lambda q:q['id'])

def fold(fam):
    return int(fam[1:])//2%4

def unpack(raw,tag):
    if tag=='1.5B':
        assert raw.shape==(1536,) and raw.dtype==np.dtype('<f4')
        return raw.astype(np.float64)
    assert raw.dtype==np.dtype('<u2') and raw.shape==((2560,) if tag=='4B' else (3584,))
    return (raw.astype('<u4')<<16).view('<f4').astype(np.float64)

def load(tag,tokenizer):
    data,archive,meta,_=r.paths(tag)
    rows=sorted(r.lines(data),key=lambda q:q['id'])
    cases=source()
    files=[r.OUT/'test.jsonl',data,archive,r.ROOT/'inputs/replicate.py',r.ROOT/'inputs/verify_replicate.py']
    if tag=='4B':
        assert not tokenizer,'Use main audit for the 4B tokenizer'
        tokens=CONFIG['direction_ids']
        layer='L24'
    else:
        layer='L21'
        tokens=r.TOKENS
        m=json.loads(meta.read_bytes())
        files.append(meta)
        assert m['model']==f'Qwen/Qwen2.5-{tag}-Instruct'
        assert m['runtime']['dtype']==r.SPECS[tag][1] and m['runtime']['batch']==1
        for name,h in r.PINS[tag].items():assert m['local_sha256'][name]==h
        for p in (data,archive,r.OUT/'test.jsonl',r.ROOT/'inputs/replicate.py'):
            assert m['sha256'][p.name]==r.sha(p)
        if tokenizer:
            from transformers import AutoTokenizer
            assert r.local_files(tag)==m['local_sha256']
            tok=AutoTokenizer.from_pretrained(r.model_dir(tag),local_files_only=True,trust_remote_code=False)
    assert tuple(sorted(tokens,key=tokens.get))==DIRS
    vectors=[]
    lengths=[]
    with np.load(archive,allow_pickle=False) as z:
        if tag!='4B':assert len(z.files)==192
        for q,c in zip(rows,cases,strict=True):
            assert all(q[k]==c[k] for k in r.KEYS)
            assert q['prefix_ids']==(CONFIG['prefix_ids'] if tag=='4B' else r.PREFIX)
            if tag!='4B':
                assert q['prefix']==r.NATIVE and q['candidate_ids']==tokens
                assert q['input_ids'][q['prompt_length']:]==r.PREFIX
                if tokenizer:
                    for k,v in r.tokenize(tok,c).items():assert q[k]==v
                length=q['prompt_length']
            else:
                length=len(q['input_ids'])
            lengths.append(length)
            v=q['logits']
            assert set(v)==set(tokens) and all(math.isfinite(t) for t in v.values())
            assert q['action']==min(v,key=lambda d:(-v[d],tokens[d]))
            if q['top_id'] in tokens.values():assert q['top_id']==tokens[q['action']]
            if tag!='4B':assert math.isfinite(q['top_logit']) and q['top_logit']>=max(v.values())
            key=q['id']+'_'+layer
            raw=z[key]
            assert hashlib.sha256(raw.tobytes()).hexdigest()==q['captures'][key]
            vectors.append(unpack(raw,tag))
    assert len(rows)==192 and np.isfinite(np.stack(vectors)).all()
    hashes={str(p.relative_to(r.ROOT)):r.sha(p) for p in files}
    return rows,np.stack(vectors),np.array(lengths,dtype=float)[:,None],hashes

def paired(rows,pred,target,margins):
    # Re-group by either of the two factors, preserving each map family.
    fixed='goal' if target=='optimal' else 'optimal'
    groups={}
    for j,row in enumerate(rows):groups.setdefault((row['family'],row[fixed]),[]).append(j)
    assert len(groups)==64
    keys=[]
    for a,b in groups.values():
        assert rows[a][target]==OPP[rows[b][target]]
        keys.append(dict(first=rows[a]['id'],second=rows[b]['id'],
                         changed=pred[a]!=pred[b],
                         both_correct=pred[a]==rows[a][target] and pred[b]==rows[b][target],
                         both_positive=margins[a]>0 and margins[b]>0,
                         mean_margin=float((margins[a]+margins[b])/2)))
    return dict(n=len(keys),held_fixed=fixed,changed=sum(k['changed'] for k in keys),
                both_correct=sum(k['both_correct'] for k in keys),
                both_positive=sum(k['both_positive'] for k in keys),
                mean_margin=float(np.mean([k['mean_margin'] for k in keys])),pairs=keys)

def behavior(rows,tokens):
    def group(rr):
        return dict(n=len(rr),hits=sum(q['action']==q['optimal'] for q in rr),
            toward_goal=sum(q['action']==q['goal'] for q in rr),
            opposite_optimal=sum(q['action']==OPP[q['optimal']] for q in rr),
            top_is_direction=sum(q['top_id'] in tokens.values() for q in rr),
            ties=sum(list(q['logits'].values()).count(max(q['logits'].values()))>1 for q in rr),
            actions={d:sum(q['action']==d for q in rr) for d in DIRS},
            by_family={i:sum(q['action']==q['optimal'] for q in rr if q['family']==i) for i in FAMILIES})
    dd=[q for q in rows if q['condition']=='detour']
    pred=[q['action'] for q in dd]
    margins=[q['logits'][q['optimal']]-q['logits'][OPP[q['optimal']]] for q in dd]
    return dict(direct=group([q for q in rows if q['condition']=='direct']),detour=group(dd),
                switch=paired(dd,pred,'optimal',margins))

def shuffle_indices():
    rng=np.random.Generator(np.random.PCG64(SEED))
    # Each four-consecutive-row block is one family in sorted detour order.
    idx=np.arange(128)[:,None].repeat(REPS+1,axis=1)
    for rep in range(1,REPS+1):
        for start in range(0,128,4):
            idx[start:start+4,rep]=start+rng.permutation(4)
    return idx

def readout(rows,x,perms,label):
    assert [q['family'] for q in rows]==[i for i in FAMILIES for _ in range(4)]
    y=np.array([DIRS.index(q[label]) for q in rows])
    folds=np.array([fold(q['family']) for q in rows])
    scores=np.full((128,REPS+1,4),np.nan)
    prior=np.empty(128,dtype=int)
    meta=[]
    for k in range(4):
        tr,ts=np.flatnonzero(folds!=k),np.flatnonzero(folds==k)
        ids,held=({rows[j]['family'] for j in a} for a in (tr,ts))
        assert (len(tr),len(ts),len(ids),len(held))==(96,32,24,8) and ids.isdisjoint(held)
        assert np.all(folds[perms[tr]]!=k)
        train=x[tr]
        mu=train.mean(0)
        xx=train-mu
        gram=xx@xx.T
        reg=float(np.trace(gram)/len(tr))
        assert reg>=0 and math.isfinite(reg)
        onehot=np.eye(4)[y[perms[tr]]]
        m=onehot.mean(0)
        assert np.all(m==m[0])
        prior[ts]=m[0].argmax()
        if reg==0:scores[ts]=m
        else:
            w=np.linalg.solve(gram+reg*np.eye(len(tr)),xx@(x[ts]-mu).T).T
            scores[ts]=(w@(onehot-m).reshape(len(tr),-1)).reshape(len(ts),REPS+1,4)+m
        meta.append(dict(fold=k,held_out=sorted(held),train_lambda=reg,train_class_prior=m[0].tolist()))
    assert np.isfinite(scores).all()
    top=scores>=scores.max(axis=-1,keepdims=True)-EPS
    picks=top.argmax(-1)
    hit=picks==y[:,None]
    counts=hit.sum(0)
    pred=[DIRS[j] for j in picks[:,0]]
    result=[]
    axis=np.empty_like(hit)
    margins=[]
    for i,row in enumerate(rows):
        d=row[label]
        a,b=y[i],DIRS.index(OPP[d])
        delta=scores[i,:,a]-scores[i,:,b]
        axis[i]=(delta>EPS)|((abs(delta)<=EPS)&(a<b))
        margins.append(float(delta[0]))
        result.append(dict(id=row['id'],test_fold=int(folds[i]),truth=d,prediction=pred[i],
            tied=bool(top[i,0].sum()>1),majority=DIRS[prior[i]],
            scores=dict(zip(DIRS,scores[i,0].tolist())),axis_margin=margins[i],
            axis_correct=bool(axis[i,0]),permuted_predictions=''.join(DIRS[j][0] for j in picks[i,1:])))
    out=dict(n=128,correct=int(counts[0]),axis_correct=int(axis[:,0].sum()),
        tied=sum(q['tied'] for q in result),majority_correct=int((prior==y).sum()),
        class_n={d:int((y==j).sum()) for j,d in enumerate(DIRS)},
        class_correct={d:int(hit[y==j,0].sum()) for j,d in enumerate(DIRS)},
        null=dict(shuffled_correct=counts[1:].tolist(),mean_correct=float(counts[1:].mean()),
                  n_ge_observed=int((counts[1:]>=counts[0]).sum()),
                  axis_correct=axis[:,1:].sum(0).tolist()),
        folds=meta,predictions=result)
    if label!='action':out['switch']=paired(rows,pred,label,margins)
    return out

def compute(tag,tokenizer):
    rows,vectors,lengths,hashes=load(tag,tokenizer)
    mask=np.array([q['condition']=='detour' for q in rows])
    detour=[q for q,keep in zip(rows,mask,strict=True) if keep]
    idx=shuffle_indices()
    results={name:{label:readout(detour,x[mask],idx,label) for label in METHOD['labels']}
             for name,x in [('residual',vectors),('prompt_length',lengths)]}
    return dict(tag=tag,method=METHOD,sha256=hashes,site='L24_O16' if tag=='4B' else 'L21_O17',
                behavior=behavior(rows,CONFIG['direction_ids'] if tag=='4B' else r.TOKENS),
                readouts=results)

def compare(a,b):
    if isinstance(a,dict):
        assert a.keys()==b.keys()
        for k,v in a.items():compare(v,b[k])
    elif isinstance(a,list):
        for v,w in zip(a,b,strict=True):compare(v,w)
    elif isinstance(a,float):
        assert math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10)
    else:assert a==b

if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('tag',choices=['4B',*r.SPECS])
    parser.add_argument('--create',action='store_true')
    parser.add_argument('--tokenizer',action='store_true')
    arg=parser.parse_args()
    path=r.paths(arg.tag)[-1]
    report=compute(arg.tag,arg.tokenizer)
    if arg.create:r.write(path,report)
    compare(report,json.loads(path.read_bytes()))
    b=report['behavior']
    print('PASS',arg.tag,'direct',b['direct']['hits'],'detour',b['detour']['hits'],
          'toward goal',b['detour']['toward_goal'],'both optimal',b['switch']['both_correct'])
    for label,v in report['readouts']['residual'].items():
        print(label,v['correct'],'of 128. Majority',v['majority_correct'],'axis',v['axis_correct'],
              'shuffled mean',v['null']['mean_correct'],'length',report['readouts']['prompt_length'][label]['correct'])
