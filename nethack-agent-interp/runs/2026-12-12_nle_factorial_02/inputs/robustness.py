"""Exploratory two-sample uncertainty over dev and test, conditional on the measured score vectors."""
import itertools,json,hashlib,sys
from pathlib import Path
import numpy as np
from policy import O,I,DIR,lines
from study import D,correct
from stats import IDS,GOALS,index,read,mean,counts
from lock import check,digest
ORDER=sorted(D,key=DIR.get)
def percentile(v):
    return [float(x) for x in np.quantile(v,[.025,.5,.975])]
def scores(d):
    return np.array([d['logits'][k] for k in ORDER],dtype=np.float64)
def calc():
    check()
    extra=json.loads((I.parent/'robustness-lock.json').read_text())
    assert all(digest(I.parent/k)==v for k,v in extra['files'].items())
    games=read('feasibility')
    assert len(games)==3072 and len({(q['id'],q['goal'],*q['actions']) for q in games})==3072
    assert all(x['success']==(x['actions']==[x['goal']]*2) for x in games)
    dev=index(read('dev'),('id','goal','step'))
    # Dimensions map, goal, step, action, using ascending token ID internally for ties.
    train=np.array([[[scores(dev[f'd{j:02d}',g,s]) for s in [1,2]] for g in ORDER] for j in range(12)])
    policy=index(read('neutral'))
    second=index(read('steps'),('id','goal','first'))
    executed=index(read('executions'),('id','goal','arm'))
    test=np.array([[[scores(policy[i,g]),scores(second[i,g,g])] for g in ORDER] for i in IDS])
    assert train.shape==(12,4,2,4) and test.shape==(48,4,2,4)
    target=np.arange(4)[None,:,None]
    def outcome(offset):
        y=(test-offset).argmax(axis=-1)==target
        return y[...,0],y.all(axis=-1)
    fitted=train.mean(axis=(0,1))
    saved=json.loads((O/'calibration.json').read_text())
    assert np.array_equal(fitted,[[saved[str(t)][a] for a in ORDER] for t in [1,2]])
    raw0,raw=outcome(0.)
    center0,center=outcome(fitted)
    for arm,y in [('raw',raw),('calibrated',center)]:
        assert np.array_equal(y,[[executed[i,g,arm]['success'] for g in ORDER] for i in IDS])
    leave=[]
    for j in range(12):
        bias=np.delete(train,j,axis=0).mean(axis=(0,1))
        first,y=outcome(bias)
        leave.append(dict(held_out=f'd{j:02d}',first=int(first.sum()),arrival=int(y.sum()),gain=float(y.mean()-raw.mean())))
    perm=[]
    for p in itertools.permutations(range(4)):
        u,v=outcome(fitted[:,p])
        perm.append(dict(label_order=[ORDER[i] for i in p],first=int(u.sum()),arrival=int(v.sum())))
    assert perm[0]['arrival']==center.sum()
    rng=np.random.Generator(np.random.PCG64(120212))
    dev_idx=rng.integers(0,12,size=(10000,12))
    test_idx=rng.integers(0,48,size=(10000,48))
    delta=[]
    dev_only=[]
    first_delta=[]
    for j in range(0,10000,100):
        weights=train[dev_idx[j:j+100]].mean(axis=(1,2))
        valid=(test[None]-weights[:,None,None]).argmax(axis=-1)==target
        block=test_idx[j:j+100]
        idx=(np.arange(100)[:,None],block)
        y=valid.all(axis=-1)
        delta.extend((y[idx].astype(int)-raw[block]).mean(axis=(1,2)))
        dev_only.extend(y.mean(axis=(1,2))-raw.mean())
        first_delta.extend((valid[...,0][idx].astype(int)-raw0[block]).mean(axis=(1,2)))
    return dict(design='Secondary, fixed model and prompts. Independently resample dev then test using complete maps (PCG64, 120212). Quantiles are 2.5, 50, 97.5 percent.',
        order=ORDER,boot_n=10000,arrival_two_sample=percentile(delta),arrival_dev_resample_only=percentile(dev_only),
        first_two_sample=percentile(first_delta),replicates_nonpositive=int(sum(x<=0 for x in delta)),
        leave_one_dev_map_out=leave,min_loo=min(r['arrival'] for r in leave),max_loo=max(r['arrival'] for r in leave),
        repeat_first=dict(raw=int(raw0.sum()),calibrated=int(center0.sum()),any_constant=48,visible_oracle=192),
        permutation_matches_or_beats=sum(r['arrival']>=int(center.sum()) for r in perm[1:]),
        permutations=perm,raw=int(raw.sum()),calibrated=int(center.sum()))
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    result=calc()
    summary=O/'robustness.json'
    if sys.argv[1:]==['--create']:
        with summary.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    else:assert not sys.argv[1:] and result==json.loads(summary.read_text())
    print('PASS',json.dumps({k:v for k,v in result.items() if k not in ('permutations','leave_one_dev_map_out')}))
