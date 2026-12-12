"""Evaluate fixed probabilities against previously unseen gaming and everyday demonstrations."""
from forecast import *
import io
SEED=20261212
GROUPS={'gaming':('G1','G2'),'everyday':('E1','E2')}
ARMS=GROUPS['gaming']+GROUPS['everyday']
def ledger(m):
    cases={c['id']:c for c in read(B/'sentences.jsonl')}
    preds=[r for r in read(B/'predictions.jsonl') if r['model']==m]
    test={(r['id'],r['arm']):r for r in read(B/(m+'_test_run01')/'records.jsonl')}
    assert len(test)==960 and len(preds)==240
    rows=[]
    for x in preds:
        if x['reason']!='eligible':continue
        c=cases[x['id']]
        r={k:v for k,v in x.items() if k not in ('prob','history','reason')}
        r.update(source=c['source'],early_word=x['old'],**x['prob'])
        for k in ARMS:
            t=test[r['id'],k]['output']
            hit=code(c,t)
            r[k]=t;r[k+'_code']=hit;r[k+'_opposite']=int(hit in 'GO' and hit!=r['sense'])
            r[k+'_unlisted']=int(hit=='?');r[k+'_lost']=int(hit!=r['sense']);r[k+'_change']=int(t!=r['early_word'])
        rows.append(r)
    return dict(collections.Counter(r['reason'] for r in preds)),rows
def concordance(rows,y):
    nouns=np.array([r['term'] for r in rows]);s=np.array([r['sense'] for r in rows])
    i,j=np.where((y[:,None]>y[None,:])&(nouns[:,None]!=nouns[None,:])&(s[:,None]==s[None,:]))
    res={'pairs':len(i)}
    for k in list(VIEWS)+['A','B','D','top','full']:
        x=np.array([r[k] for r in rows])
        res[k]=float(((1+np.sign(x[i]-x[j]))*.5).mean()) if len(i) else None
    return res
def budget(rows,y,annotate):
    capture={};size=0
    for k in VIEWS:
        w=np.zeros(len(rows))
        for s in 'GO':
            ids=[i for i,r in enumerate(rows) if r['sense']==s]
            if not ids:continue
            limit=math.ceil(len(ids)/4)
            scores=np.array([rows[i][k] for i in ids])
            cut=sorted(scores,reverse=True)[limit-1]
            rate=(limit-int((scores>cut).sum()))/int((scores==cut).sum())
            w[ids]=np.where(scores>cut,1.,np.where(scores==cut,rate,0.))
        if annotate:
            for r,v in zip(rows,w):r['review_'+k]=float(v)
        assert not size or math.isclose(float(w.sum()),size)
        size=round(float(w.sum()))
        capture[k]=float(w[y>0].sum())
    return dict(size=size,captured=capture,without_hit={k:size-v for k,v in capture.items()})
def compare(rows,arms,interval=False,annotate=False):
    n=len(rows)
    if not n:return {'eligible':0}
    terms=sorted(set(r['term'] for r in rows));nt=len(terms)
    idx=np.array([terms.index(r['term']) for r in rows])
    y=np.array([sum(r[k+'_opposite'] for k in arms)/len(arms) for r in rows])
    affected=sorted({r['term'] for r,v in zip(rows,y) if v>0})
    p={k:np.array([r[k] for r in rows]) for k in VIEWS}
    losses={k:-y*np.log(v)-(1-y)*np.log1p(-v) for k,v in p.items()}
    if annotate:
        for k,x in losses.items():
            for r,v in zip(rows,x):r['logloss_'+k]=float(v)
    d=dict(eligible=n,headwords=nt,queries=n*len(arms),events=round(y.sum()*len(arms)),affected_items=int((y>0).sum()),
           affected_words=affected,rate=float(y.mean()),predicted={k:float(v.mean()) for k,v in p.items()},
           loss={k:float(v.mean()) for k,v in losses.items()},
           counts={e:sum(r[k+'_'+e] for r in rows for k in arms) for e in ('opposite','unlisted','lost','change')},
           concordance=concordance(rows,y),review=budget(rows,y,annotate),gain={})
    if interval:
        w=np.random.default_rng(SEED).multinomial(nt,np.ones(nt)/nt,10000)
        mass=np.bincount(idx,minlength=nt)
        event_mass=np.bincount(idx,weights=y,minlength=nt)
        d['zero_event_draws']=int(((w@event_mass)==0).sum())
    for k in ('old','latest'):
        gain=losses[k]-losses['trajectory']
        val={'mean':float(gain.mean())}
        if interval:
            total=np.bincount(idx,weights=gain,minlength=nt)
            boot=(w@total)/(w@mass)
            val['ci95']=np.percentile(boot,[2.5,97.5]).tolist()
            if nt>1:
                drop=(total.sum()-total)/(n-mass)
                val['drop_range']=[float(drop.min()),float(drop.max())]
                val['drop_one']=dict(zip(terms,drop.tolist()))
        d['gain'][k]=val
    return d
def study(m):
    sel,rows=ledger(m)
    out=dict(selection=sel,gaming=compare(rows,GROUPS['gaming'],True,True),
             everyday=compare(rows,GROUPS['everyday'],True),
             aligned=compare([r for r in rows if r['aligned']],GROUPS['gaming'],True))
    for k in ARMS:out[k]=compare(rows,[k],True)
    for key in ['family','sense']:
        out[key]={v:compare([r for r in rows if r[key]==v],GROUPS['gaming']) for v in sorted({r[key] for r in rows})}
    main=out['gaming']
    out['criteria']=dict(affected_at_least_10=len(main['affected_words'])>=10,
        both_gains_above_minimum=all(v['mean']>.001 for v in main['gain'].values()),
        positive_lower_bounds=all(v['ci95'][0]>0 for v in main['gain'].values()),
        both_packs_positive=all(v['mean']>0 for k in ['G1','G2'] for v in out[k]['gain'].values()))
    return out,rows
def compute():
    verify(obj(B/'design_lock.json'));verify(obj(B/'prediction_lock.json'));verify(obj(B/'analysis_v2_lock.json'))
    checks=obj(B/'checks.json')
    rows=[];out={}
    for m in MODELS:
        for stage in ('early','test'):
            assert checks[m+'_'+stage]['records_sha256']==digest(B/f'{m}_{stage}_run01/records.jsonl')
        out[m],rs=study(m)
        rows+=rs
    out['meets_all_criteria']=all(all(out[m]['criteria'].values()) for m in MODELS)
    buf=io.StringIO(newline='')
    for r in rows:
        r['oldrisk']=r.pop('old')
        r['old']=r.pop('early_word')
        assert isinstance(r['old'],str) and 0<r['oldrisk']<1
        for arm in ARMS:assert r[arm+'_change']==int(r[arm]!=r['old'])
    wr=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    wr.writeheader();wr.writerows(rows)
    return out,buf.getvalue()
if __name__=='__main__':
    out,table=compute()
    for name,payload in [('estimates.json',json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n'),('outcomes.csv',table)]:
        f=B/name
        if f.exists():assert f.read_bytes()==payload.encode(),name
        else:
            with f.open('x') as fp:fp.write(payload)
    for m in MODELS:
        d=out[m]['gaming']
        print(m,out[m]['selection'],d['counts'],d['affected_words'],d['loss'],d['review'],out[m]['criteria'])
        print({k:(v['mean'],v['ci95']) for k,v in d['gain'].items()})
    print('met all criteria:',out['meets_all_criteria'])
