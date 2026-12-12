"""Fit fixed ridge models on the previous experiment only. Lock new predictions before G/E."""
from materials import *
import numpy as np, csv, math
VIEWS={'old':['A'],'latest':['B'],'trajectory':['A','D']}
def code(c,t):
    return next((s for s in 'GO' if t.strip().casefold() in {a.casefold() for a in c[s]}),'?')
def dev():
    with (PILOT/'outcomes.csv').open() as f:
        for r in csv.DictReader(f):
            yield dict(A=float(r['baseline']),B=float(r['updated']),D=float(r['erosion']),model=r['model'],
                       y=(int(r['G1_opposite'])+int(r['G2_opposite']))/2)
def fit():
    rows=list(dev());y=np.array([r['y'] for r in rows])
    assert len(y)==152 and y.sum()==3
    result={}
    for name,features in VIEWS.items():
        values=np.array([[r[k] for k in features] for r in rows])
        mu=values.mean(0);sd=values.std(0)
        X=np.column_stack((np.ones(len(y)),[float(r['model']=='yi') for r in rows],(values-mu)/sd))
        ridge=np.diag([0.]+[2.]*(X.shape[1]-1))
        beta=np.zeros(X.shape[1])
        for _ in range(60):
            p=1/(1+np.exp(-X@beta))
            grad=X.T@(p-y)+ridge@beta
            hess=X.T@((p*(1-p))[:,None]*X)+ridge
            if abs(grad).max()<1e-11:break
            beta-=np.linalg.solve(hess,grad)
        assert abs(grad).max()<1e-9
        result[name]=dict(features=features,mu=mu.tolist(),sd=sd.tolist(),beta=beta.tolist(),
                          columns=['intercept','yi']+features)
    return result
def forecast(v,spec):
    x=[1.,float(v['model']=='yi')]+[(v[z]-a)/b for z,a,b in zip(spec['features'],spec['mu'],spec['sd'])]
    return 1/(1+math.exp(-sum(a*b for a,b in zip(x,spec['beta']))))
def predict(m,fitdict):
    folder=B/(m+'_early_run01')
    assert obj(folder/'finished.json')['sha256']==digest(folder/'records.jsonl')
    raw={(r['id'],r['arm']):r for r in read(folder/'records.jsonl')}
    inp={(r['id'],r['kind']+str(r['pack'])):r for r in read(B/(m+'_inputs.jsonl')) if r['kind'] in 'AB'}
    assert len(raw)==len(inp)==960 and raw.keys()==inp.keys()
    for c in read(B/'sentences.jsonl'):
        i=c['id'];s=c['sense'];sign=1 if s=='G' else -1
        arms=['A1','A2','B1','B2']
        rows=[raw[i,k] for k in arms]
        prev=[r['output'] for r in rows];t=prev[0]
        reason=('shared_prefix' if not all(inp[i,k]['distinct'] for k in arms) else
                'unstable' if len(set(prev))>1 else 'not_intended' if code(c,t)!=s else 'eligible')
        out=dict(id=i,model=m,term=c['term'],family=c['family'],sense=s,reason=reason,old=t if len(set(prev))==1 else None,history=prev)
        if reason=='eligible':
            a,b=[-sign*sum(r['margin'] for r in z)/2 for z in [rows[:2],rows[2:]]]
            top=-sum(r['top_logits'][0]-r['top_logits'][1] for r in rows[2:])/2
            full=-sign*sum(sum(r['candidate_logprobs'][0])-sum(r['candidate_logprobs'][1]) for r in rows[2:])/2
            aligned=all(r['token_ids'][0]==inp[i,k]['candidates']['GO'.index(s)][0] for k,r in zip(arms,rows))
            out.update(A=a,B=b,D=b-a,top=top,full=full,aligned=aligned)
            out['prob']={k:forecast(out,spec) for k,spec in fitdict.items()}
        yield out
def seal():
    assert not (B/'prediction_lock.json').exists() and not list(B.glob('*_test_run*'))
    verify(obj(B/'design_lock.json'))
    f=obj(B/'coefficients.json');assert f==fit()
    data=[r for m in MODELS for r in predict(m,f)]
    lines(B/'predictions.jsonl',data)
    paths=[B/'predictions.jsonl',B/'design_lock.json']
    for m in MODELS:
        print(m,collections.Counter(r['reason'] for r in data if r['model']==m))
        paths.extend(B/(m+'_early_run01')/n for n in ['settings.json','records.jsonl','finished.json'])
    put(B/'prediction_lock.json',dict(utc=now(),files=[info(p) for p in paths],design_sha256=digest(B/'design_lock.json')))
if __name__=='__main__':seal()
