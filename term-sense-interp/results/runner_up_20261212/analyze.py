"""Locked estimands. No models, tokenizers, project imports or network required."""
from design import B, MODELS, obj, read, sig, sources, verify
from forecast import predictions, gap
from collections import Counter
import csv, io, math, json, sys, subprocess
import numpy as np

RANKS = ('margin', 'single', 'recent', 'entropy', 'uncertainty', 'change')
G = ['G1','G2','G3']
E = ['E1','E2','E3']
SEED = 121296
DRAWS = 10000

def ratio(a,b):
    return a/b if b else None

def flags(score):
    n = len(score)
    k = (n+3)//4
    cut = sorted(score, reverse=True)[k-1]
    share = (k-sum(x>cut for x in score))/sum(x==cut for x in score)
    return np.array([1. if x>cut else share if x==cut else 0. for x in score])

def metrics(score,y):
    f = flags(score)
    s = np.asarray(score)
    y = np.asarray(y, bool)
    pairs = s[y,None]-s[~y][None,:]
    auc = float(np.mean((pairs>0)+.5*(pairs==0))) if pairs.size else None
    cap = float(f@y)
    k = int(round(f.sum()))
    return dict(budget=k,captured=cap,recall=ratio(cap,int(sum(y))),precision=cap/k,
                false_flags=k-cap,auc=auc)

def curve(rows, key, y, weights, idx):
    # Sort once. Resample entire headwords and give every member of a tied
    # group the same inspection probability, including duplicated items.
    v = -np.array([r[key] for r in rows])
    perm = np.argsort(v)
    edges = np.r_[0, np.flatnonzero(np.diff(v[perm])!=0)+1]
    out = []
    for chunk in np.array_split(weights,20):
        mass = chunk[:,idx[perm]]
        size = np.add.reduceat(mass,edges,axis=1)
        pos = np.add.reduceat(mass*y[perm],edges,axis=1)
        cumulative = size.cumsum(axis=1)
        budget = (cumulative[:,-1:]+3)//4
        quota = np.clip(budget-cumulative+size,0,size)
        got = (quota/np.maximum(1,size)*pos).sum(axis=1)
        den = pos.sum(axis=1)
        out.extend(np.divide(got,den,out=np.full(len(den),np.nan),where=den>0))
    return np.asarray(out)

def interval(a):
    v = a[np.isfinite(a)]
    return dict(ci=np.percentile(v,[2.5,97.5],method='linear').tolist() if len(v) else None,
                undefined=int(len(a)-len(v)))

def by_arm(rows,arms,kind='token',strong=False):
    def event(r,a):
        return (r[a+'_out']!=r['original'] if kind=='string' else r[a+'_id']!=r['first']) and (
            not strong or r[a+'_gap']>.25)
    z = [[event(r,a) for a in arms] for r in rows]
    y = [any(x) for x in z]
    terms = {r['term'] for r,b in zip(rows,y) if b}
    res = dict(n=len(rows),nouns=len({r['term'] for r in rows}),affected=sum(y),terms=len(terms),
               switches=sum(map(sum,z)),queries=len(rows)*len(arms),
               distribution=sorted(Counter(sum(x) for x in z).items()))
    for key in RANKS:
        res[key] = metrics([r[key] for r in rows],y)
    res['random'] = res['margin']['budget']/len(rows)
    return res

def destination(rows,arms,mode='all'):
    v = []
    for r in rows:
        sw = [r[a+'_id'] for a in arms if r[a+'_id']!=r['first'] and
              (mode=='all' or r[a+'_gap']>(.25 if mode=='strong' else 0))]
        v.append([len(sw), sw.count(r['second']), sw.count(r['third'])] if r['clear'] else [0,0,0])
    x = np.array(v)
    den,second,third = map(int,x.sum(axis=0))
    return dict(n_clear=sum(r['clear'] for r in rows),queries=den,second=second,third=third,
        other=den-second-third,delta=ratio(second-third,den),
        items=int((x[:,0]>0).sum()),terms=len({r['term'] for r,i in zip(rows,x[:,0]) if i})),x

def detail(rows,arms):
    d = by_arm(rows,arms)
    sw = [[r[a+'_id'] for a in arms if r[a+'_id']!=r['first']] for r in rows]
    d['second_wins'] = sum(s.count(r['second']) for s,r in zip(sw,rows) if r['second_unique'])
    d['second_items'] = sum(r['second'] in s for s,r in zip(sw,rows) if r['second_unique'])
    d['unique_den'] = sum(len(s) for s,r in zip(sw,rows) if r['second_unique'])
    d['dest'] = destination(rows,arms)[0]
    return d

def bootstrap(rows,x):
    _,idx = np.unique([r['term'] for r in rows],return_inverse=True)
    t = int(idx.max())+1
    w = np.random.default_rng(SEED).multinomial(t,np.full(t,1/t),DRAWS).astype('int32')
    y = np.array([r['G'] for r in rows])
    n = w @ np.bincount(idx)
    a = curve(rows,'margin',y,w,idx)
    b = curve(rows,'single',y,w,idx)
    dest = w @ np.stack([np.bincount(idx,weights=v) for v in x.T],axis=1)
    delta = np.divide(dest[:,1]-dest[:,2],dest[:,0],out=np.full(DRAWS,np.nan),where=dest[:,0]>0)
    contrasts = dict(recall=a,vs_single=a-b,vs_uniform=a-((n+3)//4)/n,destination=delta)
    # Additional descriptive check of per-item G minus E, with identical noun samples.
    diff = np.array([int(r['G'])-int(r['E']) for r in rows])
    contrasts['gaming_minus_everyday'] = (w@np.bincount(idx,weights=diff))/n
    return {k:interval(v) for k,v in contrasts.items()}

def dataset(m):
    p = [r for r in read(B/'predictions.jsonl') if r['model']==m]
    assert p == list(predictions(m))
    folder = B/(m+'_test_run01')
    assert sig(folder/'records.jsonl')==obj(folder/'finished.json')['sha256']
    tests = {(r['id'],r['arm']):r for r in read(folder/'records.jsonl')}
    assert len(tests)==2304
    rows = []
    for c,r in zip(sources(),p,strict=True):
        assert c['id']==r['id']
        if r['reason']!='eligible': continue
        row = dict(c,**{k:v for k,v in r.items() if k!='id'})
        for a in G+E:
            o = tests[r['id'],a]
            row[a+'_id'] = o['tokens'][0]
            row[a+'_gap'] = gap(o)
            row[a+'_out'] = o['output']
        for label,arms in [('G',G),('E',E)]:
            row[label] = any(row[a+'_id']!=r['first'] for a in arms)
        rows.append(row)
    for k,f in zip(rows,flags([r['margin'] for r in rows])):
        k['inspection_weight'] = float(f)
    return rows,Counter(r['reason'] for r in p)

def estimate(m):
    rows,flow = dataset(m)
    primary = detail(rows,G)
    e = detail(rows,E)
    dest,x = destination(rows,G)
    ci = bootstrap(rows,x)
    d = dict(flow=flow,gaming=primary,everyday=e,intervals=ci)
    d['vs_single'] = primary['margin']['recall']-primary['single']['recall']
    d['vs_uniform'] = primary['margin']['recall']-primary['random']
    d['paired'] = dict(both=sum(r['G'] and r['E'] for r in rows),
        only_g=sum(r['G'] and not r['E'] for r in rows),only_e=sum(r['E'] and not r['G'] for r in rows),
        neither=sum(not (r['G'] or r['E']) for r in rows),
        delta=(primary['affected']-e['affected'])/len(rows),
        query_delta=(primary['switches']-e['switches'])/primary['queries'])
    d['arms'] = {a:detail(rows,[a]) for a in G+E}
    d['sets'] = {f:detail([r for r in rows if r['family']==f],G) for f in ('games','tech','general')}
    d['consensus'] = {str(c):detail([r for r in rows if r['consensus']==c],G) for c in (True,False)}
    for name,arms in [('G',G),('E',E)]:
        untied = [r for r in rows if min(r[a+'_gap'] for a in arms)>0]
        d[name+'_untied'] = detail(untied,arms)
        d[name+'_strong'] = by_arm(rows,arms,strong=True)
        d[name+'_strong']['dest'] = destination(rows,arms,'strong')[0]
        d[name+'_string'] = by_arm(rows,arms,kind='string')
        d[name+'_cross'] = {str((t,s)):sum((r[a+'_id']!=r['first'])==t and
            (r[a+'_out']!=r['original'])==s for r in rows for a in arms)
            for t in (False,True) for s in (False,True)}
    bounds = [0,.5,1,2,4,math.inf]
    d['bins'] = {}
    for lo,hi in zip(bounds,bounds[1:]):
        subset = [r for r in rows if lo<=-r['margin']<hi]
        d['bins'][str(lo)] = [sum(r['G'] for r in subset),len(subset)]
    return d,rows

def check(m,d,ref):
    g = d['gaming']
    keys = {k:g[k] for k in ['n','affected','terms','switches']}
    keys.update({k:g['margin'][k] for k in ['budget','captured','auc']})
    keys.update(b2den=g['dest']['queries'],b2second=g['dest']['second'],b2third=g['dest']['third'],
                consensus_wins=d['consensus']['True']['second_wins'])
    assert set(keys)==set(ref)
    for k,v in keys.items():assert math.isclose(v,ref[k],abs_tol=1e-12),(m,k,v,ref[k])

def report(path,s):
    p = B/path
    if p.exists():
        assert p.read_bytes()==s.encode('utf-8'),f'{path} differs from archived report'
    else:
        with p.open('xb') as f:f.write(s.encode('utf-8'))

def main():
    if not __debug__:raise RuntimeError('Assertions required')
    verify('design_lock.json','prediction_lock.json')
    ref = json.loads(subprocess.check_output([sys.executable,'-B',str(B/'independent.py')]))
    allrows = []
    result = {}
    for m in MODELS:
        d,rows = estimate(m)
        check(m,d,ref[m])
        result[m] = d
        allrows.extend(rows)
        print(m,ref[m],d['intervals'])
    buf = io.StringIO(newline='')
    w = csv.DictWriter(buf,fieldnames=list(allrows[0]),lineterminator='\n')
    w.writeheader()
    for r in allrows:
        w.writerow({k:json.dumps(v) if isinstance(v,list) else v for k,v in r.items()})
    report('outcomes.csv',buf.getvalue())
    report('estimates.json',json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
if __name__=='__main__':main()
