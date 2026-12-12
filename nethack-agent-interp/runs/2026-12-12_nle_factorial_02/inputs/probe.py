"""Grouped cross-validated direction readouts. No model calls or fitted test transformations.

Usage from this run directory: python3 -B inputs/probe.py --create
An invocation without --create reconstructs the report from frozen records and checks it.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform

# Keep small dense products reproducible on the local BLAS.
for env in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[env]='1'
import numpy as np

RUN=Path(__file__).resolve().parents[1]
OUT=RUN/'outputs'
IDS=tuple(f't{i:02d}' for i in range(48))
DIRS=('west','east','north','south')  # Ascending direction-token ID for ties, as for primary task.
ROWS=tuple((g,d) for g in IDS for d in DIRS)
SITES=('L24_O16','L24_O10','L32_O16')
COUNT=199
SEED=121248
FOLDS=6
EPS=1e-10
METHOD={
    'task':'Which of the four goal directions appeared in the input, not which action was proposed?',
    'unit':'48 maps with four goal variants each. Each map appears in just one test fold: integer ID modulo six.',
    'estimator':'Linear multiclass least-squares ridge on one-hot goals. Train-only mean centering of X and Y, unpenalized intercept. Sum squared loss, lambda = mean centered training row squared norm. If zero, use only the intercept. No tuning or feature standardization.',
    'features':'One vector per item in each independent readout. Length uses the original neutral prompt token count before the fixed answer prefix. No held-out within-map centering or transductive transforms.',
    'direction_order':list(DIRS),'abs_tie_tolerance':EPS,
    'tie_rule':'First class within absolute tolerance of maximum, ordered by ascending token ID.',
    'control':'199 PCG64 random label permutations per map, reused across folds and readouts. Apply only to training labels within map. Score against unchanged true test labels. The exceedance count is a diagnostic, not a permutation-test p-value.',
    'permutation_seed':SEED,'permutations':COUNT,
    'limitations':'Exploratory decodability on selected starts. This neither establishes use of the readout nor distinguishes spatial coding from character placement, tokenization or an emerging action preference.',
}

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def rows(p):
    return [json.loads(s) for s in p.read_text().splitlines() if s.strip()]

def features():
    src=rows(OUT/'neutral.jsonl')
    data={(q['id'],q['goal']):q for q in src}
    assert len(src)==len(data)==192 and set(data)==set(ROWS)
    origin={}
    for q in rows(OUT/'transfer.jsonl'):
        if q['kind']!='base':continue
        for k,h in q['captures'].items():
            if not k.endswith(SITES):continue
            assert k not in origin,k
            origin[k]=(h,q['prompt_length'])
    keys={f'{i}_{d}_{s}' for i,d in ROWS for s in SITES}
    assert set(origin)==keys
    blocks={s:[] for s in SITES}
    with np.load(OUT/'vectors.npz',allow_pickle=False) as f:
        assert keys.issubset(f.files)
        for i,d in ROWS:
            for s in SITES:
                k=f'{i}_{d}_{s}'
                v=f[k]
                assert v.shape==(2560,) and v.dtype==np.dtype('<u2')
                assert origin[k]==(hashlib.sha256(v.tobytes()).hexdigest(), len(data[i,d]['input_ids'])),k
                # Reinterpret the high 16 bits as bfloat16, retain exact values in float64.
                x=(v.astype('<u4') << np.uint32(16)).view('<f4').astype(np.float64)
                assert np.isfinite(x).all()
                blocks[s].append(x)
    X={s:np.stack(blocks[s]) for s in SITES}
    X['prompt_length']=np.array([[len(data[r]['input_ids'])] for r in ROWS],dtype=np.float64)
    return X,data

def design():
    y=np.array([DIRS.index(d) for _,d in ROWS],dtype=np.int64)
    fold=np.array([int(i[1:])%FOLDS for i,_ in ROWS])
    rng=np.random.Generator(np.random.PCG64(SEED))
    # The permuted labels are only ever indexed by training rows in predict().
    labels=np.empty((len(y),COUNT+1),dtype=int)
    labels[:,0]=y
    for r in range(1,COUNT+1):
        for start in range(0,len(y),4):
            labels[start:start+4,r]=rng.permutation(4)
    assert (np.sort(labels.reshape(48,4,-1),axis=1)==np.arange(4)[None,:,None]).all()
    return y,fold,labels

def predict(x,fold,labels):
    scores=np.empty((192,COUNT+1,4))
    regs=[]
    for f in range(FOLDS):
        train=np.flatnonzero(fold!=f)
        test=np.flatnonzero(fold==f)
        assert (len(train),len(test))==(160,32)
        assert not set(train//4)&set(test//4)
        mu=x[train].mean(axis=0)
        xt=x[train]-mu
        xv=x[test]-mu
        yt=np.eye(4)[labels[train]]
        mean=yt.mean(axis=0)
        assert np.all(mean==.25)
        gram=xt@xt.T
        reg=float(np.trace(gram)/len(train))
        assert np.isfinite(reg) and reg>=0
        regs.append(reg)
        if reg==0:
            scores[test]=mean
        else:
            # Solve once per fold. The training labels change, the design never does.
            weights=np.linalg.solve(gram+reg*np.eye(len(train)),xt@xv.T).T
            scores[test]=(weights@(yt-mean).reshape(len(train),-1)).reshape(len(test),COUNT+1,4)+mean
    assert np.isfinite(scores).all()
    ties=scores>=scores.max(axis=2,keepdims=True)-EPS
    return ties.argmax(axis=2),scores[:,0],regs,ties[:,0].sum(axis=1)>1

def metrics(y,fold,labels,x):
    picks,scores,regs,ties=predict(x,fold,labels)
    ok=picks==y[:,None]
    totals=ok.sum(axis=0)
    full_maps=ok.reshape(48,4,-1).all(axis=1).sum(axis=0)
    out=[]
    for n,(mapid,d) in enumerate(ROWS):
        out.append({'id':mapid,'goal':d,'test_fold':int(fold[n]),'prediction':DIRS[picks[n,0]],
                    'scores':dict(zip(DIRS,scores[n].tolist())),'tied':bool(ties[n]),
                    'permuted_predictions':''.join(DIRS[i][0] for i in picks[n,1:])})
    return {
        'correct':int(totals[0]),'n':192,'top1':float(totals[0]/192),
        'correct_by_goal':{d:int(ok[y==j,0].sum()) for j,d in enumerate(DIRS)},
        'n_per_direction':48,'maps_all_four_correct':int(full_maps[0]),'map_count':48,
        'correct_by_fold':[int(ok[fold==j,0].sum()) for j in range(FOLDS)],
        'train_lambda_by_fold':regs,'n_ties':int(ties.sum()),
        'null':{'n_ge_observed':int((totals[1:]>=totals[0]).sum()),
                'mean_correct':float(totals[1:].mean()),'maximum_correct':int(totals[1:].max()),
                'correct_counts':totals[1:].tolist(),'full_map_counts':full_maps[1:].tolist()},
        'predictions':out,
    }

def compute():
    x,data=features()
    y,fold,labels=design()
    hashes={name:sha(OUT/name) for name in ('neutral.jsonl','transfer.jsonl','vectors.npz')}
    lens=x['prompt_length'].reshape(48,4)
    same=(lens==lens[:,0,None]).all(axis=1)
    sites={name:metrics(y,fold,labels,xx) for name,xx in x.items()}
    if same.all():assert sites['prompt_length']['correct']==48
    return dict(method=METHOD,script_sha256=sha(Path(__file__)),input_sha256=hashes,
                python=platform.python_version(),numpy=np.__version__,
                folds={str(f):[i for i in IDS if int(i[1:])%FOLDS==f] for f in range(FOLDS)},
                maps_with_length_matched_goals=int(same.sum()),readouts=sites)

def compare(report,record):
    # Preserve executed numeric scores. Only tolerate ordinary solver rounding on a rerun.
    for meta in ('python','numpy'):
        report.pop(meta);record.pop(meta)
    for name in report['readouts']:
        x=report['readouts'][name]
        y=record['readouts'][name]
        np.testing.assert_allclose(x.pop('train_lambda_by_fold'),y.pop('train_lambda_by_fold'),rtol=1e-10,atol=1e-10)
        for r,t in zip(x['predictions'],y['predictions'],strict=True):
            a,b=r.pop('scores'),t.pop('scores')
            assert set(a)==set(b)==set(DIRS)
            np.testing.assert_allclose([a[d] for d in DIRS],[b[d] for d in DIRS],rtol=1e-10,atol=1e-10)
    assert report==record

if __name__=='__main__':
    if not __debug__:raise SystemExit('Run with assertions enabled')
    ap=argparse.ArgumentParser()
    ap.add_argument('--create',action='store_true',help='Write once, only after the protocol lock')
    opt=ap.parse_args()
    path=OUT/'probe.json'
    result=compute()
    for name,v in result['readouts'].items():
        print(name,v['correct'],'of 192',v['correct_by_goal'],'all four',v['maps_all_four_correct'],
              'null mean',v['null']['mean_correct'],'>= observed',v['null']['n_ge_observed'])
    if opt.create:
        with path.open('x') as handle:
            print(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2),file=handle)
    compare(result,json.loads(path.read_bytes()))
    print('PASS: six map-held-out folds; 199 train-only controls per readout')
