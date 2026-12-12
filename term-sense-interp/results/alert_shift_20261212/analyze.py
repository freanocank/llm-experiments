"""Score frozen rankings against fresh packs, with clustered paired uncertainty."""
import numpy as np
import csv, math, io, itertools
from prepare import BASE, ORIG, MODELS, obj, read, verify, digest, code, put
SCORES=('baseline','updated','erosion')
SEED=20261212
def ledger(m):
    d=BASE/(m+'_run01')
    assert digest(d/'records.jsonl')==obj(d/'checks.json')['sha256']==obj(d/'finished.json')['sha256']
    src={x['id']:x for x in read(ORIG/'sentences.jsonl')}
    features=list(read(BASE/(m+'_features.jsonl')))
    res={(x['id'],x['arm']+str(x['pack'])):x for x in read(d/'records.jsonl')}
    assert len(res)==480
    eligible=[]
    for f in features:
        if f['reason']!='eligible': continue
        i=f['id'];c=src[i]
        assert f['old'].count(f['old'][0])==4 and code(c,f['old'][0])==f['sense']
        row=dict(f,old=f['old'][0],source=c['source'])
        for name in ('G1','G2','E1','E2'):
            r=res[i,name]
            h=code(c,r['output'])
            row.update({name:r['output'],name+'_code':h,name+'_opposite':int(h not in ('?',c['sense'])),
                        name+'_unlisted':int(h=='?'),name+'_loss':int(h!=c['sense']),
                        name+'_change':int(r['output']!=row['old'])})
        eligible.append(row)
    return features,eligible

def summarize(rows,packs,endpoint='opposite',interval=False):
    terms=sorted({z['term'] for z in rows})
    n=len(terms)
    groups=np.array([terms.index(z['term']) for z in rows],dtype=int)
    senses=np.array([z['sense'] for z in rows])
    y=np.array([sum(r[p+'_'+endpoint] for p in packs) for r in rows])
    scores=np.array([[r[k] for k in SCORES] for r in rows])
    affected=sorted({r['term'] for r,c in zip(rows,y) if c>0})
    d=dict(packs=packs,endpoint=endpoint,items=len(rows),nouns=n,queries=len(packs)*len(rows),
           events=int(y.sum()),affected_items=int((y>0).sum()),affected_nouns=affected)
    d['counts']={k:sum(r[p+'_'+k] for r in rows for p in packs)
                 for k in ('opposite','unlisted','loss','change')}
    # Exactly one orientation for every eligible item pair with unequal event fractions.
    u,v=np.where((y[:,None]>y[None,:]) & (senses[:,None]==senses[None,:]) & (groups[:,None]!=groups[None,:]))
    d.update(pairs=len(u),C={k:None for k in SCORES},delta=None,interval=None)
    if not len(u):return d
    wins=(1+np.sign(scores[u]-scores[v]))/2
    d['C']=dict(zip(SCORES,wins.mean(axis=0).tolist()))
    d['delta']=float((wins[:,1]-wins[:,0]).mean())
    if not interval or len(affected)<2:return d
    # Reduce all ordered item pairs to matrices of noun-pair credits before resampling.
    def mat(w):
        return np.bincount(groups[u]*n+groups[v],weights=w,minlength=n*n).reshape(n,n)
    denom=mat(np.ones(len(u)))
    diff=mat(wins[:,1]-wins[:,0])
    def score(weights):
        total=((weights@denom)*weights).sum(axis=1)
        credit=((weights@diff)*weights).sum(axis=1)
        return np.divide(credit,total,out=np.full_like(credit,np.nan),where=total>0)
    draw=np.random.default_rng(SEED).multinomial(n,np.ones(n)/n,10000).astype(float)
    boot=score(draw)
    loo=score(1-np.eye(n))
    d['interval']=np.nanpercentile(boot,[2.5,97.5]).tolist() if np.isfinite(boot).any() else None
    d['undefined_draws']=int(np.isnan(boot).sum())
    d['drop_one_noun']={t:float(k) if np.isfinite(k) else None for t,k in zip(terms,loo)}
    d['drop_range']=[float(np.nanmin(loo)),float(np.nanmax(loo))] if np.isfinite(loo).any() else None
    return d

def budget(rows):
    def flags(k):
        out=[]
        for sense in 'GO':
            sub=[r for r in rows if r['sense']==sense]
            kmax=math.ceil(len(sub)/4)
            v=sorted([r[k] for r in sub],reverse=True)
            cutoff=v[kmax-1]
            factor=(kmax-sum(x>cutoff for x in v))/v.count(cutoff)
            for r in sub:
                out.append((r['id'],1. if r[k]>cutoff else factor if r[k]==cutoff else 0.))
        return dict(out)
    f={k:flags(k) for k in SCORES}
    for r in rows:
        for k in SCORES:r['flag_'+k]=f[k][r['id']]
    return dict(budget=sum(f['baseline'].values()),
                swaps=sum(abs(f['updated'][i]-w) for i,w in f['baseline'].items())/2,
                captured={k:{e:sum(r['flag_'+k]*(r['G1_'+e]+r['G2_'+e]) for r in rows)
                             for e in ('opposite','loss','change')} for k in SCORES})
def study(m):
    fs,r=ledger(m)
    main=('G1','G2')
    out={'selection':dict(collections.Counter(t['reason'] for t in fs)),
         'gaming':summarize(r,main,interval=True),'everyday':summarize(r,('E1','E2'),interval=True),
         'review':budget(r),'aligned':summarize([t for t in r if t['aligned']],main,interval=True)}
    for e in ('loss','change'):out[e]=summarize(r,main,e,True)
    for pack in ('G1','G2','E1','E2'):out[pack]=summarize(r,(pack,))
    for s in 'GO':
        out['sense_'+s]=summarize([t for t in r if t['sense']==s],main)
    return out,r
import collections
def compute():
    verify()
    allrows=[];summary={}
    for m in MODELS:
        summary[m],rows=study(m);allrows+=rows
    buf=io.StringIO(newline='')
    w=csv.DictWriter(buf,fieldnames=list(allrows[0]),lineterminator='\n')
    w.writeheader();w.writerows(allrows)
    return summary,buf.getvalue()
if __name__=='__main__':
    import json
    s,table=compute()
    for name,content in [('outcomes.csv',table),('estimates.json',json.dumps(s,ensure_ascii=False,indent=2,allow_nan=False)+'\n')]:
        p=BASE/name
        if p.exists():assert p.read_text()==content, name+' differs. Use a separate directory for a new analysis.'
        else:
            with p.open('x') as f:f.write(content)
    for m in MODELS:
        for k,v in s[m].items():
            if k in ['selection','review']:print(m,k,v);continue
            print(m,k,v['items'],v['events'],v['affected_items'],len(v['affected_nouns']),v['pairs'],[round(x,3) if x!=None else None for x in v['C'].values()],v['delta'],v['interval'],v['counts'])
