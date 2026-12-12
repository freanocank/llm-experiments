"""Locked centered probe -> held-out shifted camera. NumPy only.

--create writes the cross-format predictions once. No arguments verifies them.
"""
import argparse
import probe as p
import binding_probe as bp
import camera
import lock
import numpy as np
from verify_transfer import unpack

REPORT=p.OUT/'camera_probe.json'
DRAWS=np.random.Generator(np.random.PCG64(121202)).integers(0,48,size=(20000,48))

def describe(rows,scores,tol,check=None):
    assert scores.shape==(192,4) and np.isfinite(scores).all()
    pred=[]
    for row,v,(i,g) in zip(rows,scores,p.ROWS,strict=True):
        a=row['absolute']
        assert row['id']==i and row['goal']==g
        assert np.dot(camera.DELTA[g],camera.DELTA[a])==0
        choice,tied=bp.decide(v,tol)
        if check is not None:assert choice==row[check]
        hit='relative' if choice==g else 'absolute' if choice==a else 'other'
        pred.append(dict(id=i,goal=g,absolute=a,offset=row['offset'],test_fold=int(i[1:])%6,
                         prediction=choice,tied=tied,hit=hit,scores=dict(zip(p.DIRS,v.tolist()))))
    def counts(rr):
        c={k:sum(r['hit']==k for r in rr) for k in ('relative','absolute','other')}
        return dict(**c,n=len(rr),ties=sum(r['tied'] for r in rr),
                    difference=(c['relative']-c['absolute'])/len(rr))
    maps={i:counts([r for r in pred if r['id']==i]) for i in p.IDS}
    values=np.array([r['difference'] for r in maps.values()])
    assert all(r['n']==4 for r in maps.values())
    ci=np.quantile(values[DRAWS].mean(1),[.025,.975])
    overall=counts(pred)
    assert overall['difference']==values.mean()
    return dict(overall=overall,ci95=ci.tolist(),maps=maps,
                positive=int((values>0).sum()),negative=int((values<0).sum()),zero=int((values==0).sum()),
                by_goal={d:counts([r for r in pred if r['goal']==d]) for d in p.DIRS},
                by_absolute={d:counts([r for r in pred if r['absolute']==d]) for d in p.DIRS},
                predictions=pred)

def compute():
    camera.freeze()
    lock.extra('probe',False)
    camera.verify()
    archived=bp.read(p.OUT/'probe.json')
    for name,h in archived['input_sha256'].items():assert p.sha(p.OUT/name)==h
    train,_=p.features()
    records={(r['id'],r['goal']):r for r in camera.lines(camera.RAW)}
    assert set(records)==set(p.ROWS)
    rows=[records[k] for k in p.ROWS]
    for i in p.IDS:
        assert {r['absolute'] for r in rows if r['id']==i}==set(p.DIRS)
    results={}
    with np.load(camera.VECTORS,allow_pickle=False) as vec:
        for s in p.SITES:
            new=np.stack([unpack(vec[f'{i}_{g}_{s}']) for i,g in p.ROWS])
            # fit_transfer expects two adjacent test rows per display. Supply two
            # identical copies, check equality and count each camera input once.
            paired=bp.fit_transfer(s,train[s],new.repeat(2,axis=0),archived['readouts'][s])
            np.testing.assert_allclose(paired[::2],paired[1::2],atol=1e-12,rtol=0)
            results[s]=describe(rows,paired[::2],p.EPS)
    z=np.array([[r['logits'][d] for d in p.DIRS] for r in rows])
    offset=bp.read(p.OUT/'calibration.json')['1']
    results['raw']=describe(rows,z,0,'action')
    results['centered']=describe(rows,z-np.array([offset[d] for d in p.DIRS]),0,'centered')
    files=[camera.LOCK,camera.RAW,camera.VECTORS,p.OUT/'probe.json',p.OUT/'calibration.json']
    return dict(input_sha256={str(f.relative_to(p.RUN)):p.sha(f) for f in files},
                description='Exploratory. First choice on 192 shifted displays, centered fixed single-G training maps only. Centered policy subtracts fixed development logit offsets. No test centering.',
                contrast='Relative hit rate minus absolute screen-position hit rate. Other choices retained. 48 equally weighted maps of four trials. Scores are ridge outputs or four conditional logits.',
                uncertainty='Percentile 95% intervals, shared 20,000 map resamples PCG64(121202), conditional on frozen overlapping training folds, no refitting. Cropping and padding also change context.',
                readouts=results)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('--create',action='store_true')
    args=parser.parse_args()
    result=compute()
    if args.create:bp.save(REPORT,result)
    for k,r in result['readouts'].items():print(k,r['overall'],r['ci95'])
    bp.verify(result,bp.read(REPORT))
    print('PASS camera readouts')
