"""Exploratory replay of alternative policies on the complete 4 x 192 factorial of recorded shifts.
No new model calls. No fitting on evaluation cases. Default regularization only.
"""
import json,sys
from collections import Counter,defaultdict
import numpy as np
from policy import lines,DIR,O,choose
from repair import unpack
from maps import OP
from gates import features
def ridge(train,x,labels,c):
    mu=train.mean(0)
    z=train-mu
    g=z@z.T
    y=np.eye(len(c))[[c.index(v) for v in labels]]
    w=z.T@np.linalg.solve(g+np.trace(g)/len(train)*np.eye(len(train)),y-y.mean(0))
    s=(x-mu)@w+y.mean(0)
    return [c[next(i for i,v in enumerate(row) if v>=row.max()-1e-10)] for row in s]
def analyze():
    dev=sorted(lines(O/'dev.jsonl'),key=lambda r:r['id'])
    test=sorted(lines(O/'test.jsonl'),key=lambda r:r['id'])
    patch={s['id']:s for s in lines(O/'repair.jsonl')}
    extra={r['id']:r for r in lines(O/'gates.jsonl')}
    q=test+[dict(r,grid=extra[r['id']]['grid'],**extra[r['id']]['raw']) for r in test if r['id'] in extra]
    a=dev+q
    ds=np.array([r['condition']=='detour' for r in dev])
    split={'detour':[i for i,r in enumerate(test) if r['condition']=='detour'],
        'direct':[i for i,r in enumerate(test) if r['condition']=='direct'],'new':[i for i in range(len(test),len(q))]}
    results={}
    with np.load(O/'dev_states.npz') as d,np.load(O/'states.npz') as t,np.load(O/'gates.npz') as s:
        rep=np.stack([unpack((d if j<len(dev) else t)[r['id']+'_L24']) if j<288 else unpack(s[r['id']]) for j,r in enumerate(a)])
    # A direction-only baseline can use the line of sight and the nearest wall.
    # It cannot resolve a detour tie. Report separately from fitted policies.
    for kind in ['cells','logits','state']:
        x=rep if kind=='state' else np.stack([features(r,kind) for r in a])
        train,held=x[:len(dev)],x[len(dev):]
        direct=ridge(train,held,[r['condition'] for r in dev],['detour','direct'])
        goal=ridge(train,held,[r['goal'] for r in dev],list(DIR))
        mixed=ridge(train,held,[r['optimal'] for r in dev],list(DIR))
        det=ridge(train[ds],held,[r['optimal'] for r in dev if r['condition']=='detour'],list(DIR))
        composite=[g if c=='direct' else b for g,c,b in zip(goal,direct,det)]
        if kind=='state':
            for j,r in enumerate(test):
                p=patch[r['id']]
                assert det[j]==p['pred']
                for v in [mixed[j],composite[j]]:assert p['shifts'][v]['action']==v
            assert all(extra[r['id']]['pred']==det[j] for j,r in enumerate(q) if j>=192)
        result={}
        for k,pred in [('detour_only',det),('mixed',mixed),('composite',composite),('condition',direct),('goal',goal)]:
            label=k if k in ('condition','goal') else 'optimal'
            groups={}
            for m,ix in split.items():
                hit=[pred[j]==q[j][label] for j in ix]
                pairs=defaultdict(list)
                for j,h in zip(ix,hit):pairs[q[j]['family'],q[j]['goal']].append(h)
                groups[m]=dict(correct=sum(hit),n=len(hit),both=sum(all(v) for v in pairs.values()) if m!='direct' else None)
            result[k]=dict(summary=groups,pred=pred)
        results[kind]=result
    return dict(labels=[r['id']+('_new' if j>=192 else '') for j,r in enumerate(q)],models=results)
if __name__=='__main__':
    doc=analyze()
    p=O/'mixed.json'
    if sys.argv[1:]==['create']:
        with p.open('x') as f:json.dump(doc,f,indent=2)
    assert doc==json.loads(p.read_bytes())
    for k,s in doc['models'].items():
        print('PASS',k,{v:[u['correct'] for u in e['summary'].values()] for v,e in s.items()})
