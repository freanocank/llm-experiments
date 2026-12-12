"""Additional sensitivity plan set during early probing, before any G/E outputs. No model inference."""
from analysis import *
def fit_secondary(rows,features,ridge):
    y=np.array([r['y'] for r in rows])
    vals=np.array([[r[k] for k in features] for r in rows])
    center=vals.mean(0);sd=vals.std(0)
    z=np.column_stack((np.ones(len(y)),[r['model']=='yi' for r in rows],(vals-center)/sd))
    d=np.diag([0.]+[ridge]*(z.shape[1]-1));w=np.zeros(z.shape[1])
    for step in range(80):
        p=1/(1+np.exp(-(z@w)))
        g=z.T@(p-y)+d@w
        if max(abs(g))<1e-10:break
        w-=np.linalg.solve(z.T@((p*(1-p))[:,None]*z)+d,g)
    assert max(abs(g))<1e-9
    return dict(features=features,mu=center.tolist(),sd=sd.tolist(),beta=w.tolist())
def settings():
    train=list(dev())
    with (PILOT/'outcomes.csv').open() as f:terms=[r['term'] for r in csv.DictReader(f)]
    assert {t for t,r in zip(terms,train) if r['y']>0}=={'gear','race','server'}
    coeffs={}
    for omit,penalty in [(None,2.),(None,.5),(None,8.),('gear',2.),('race',2.),('server',2.)]:
        group=[r for t,r in zip(terms,train) if t!=omit]
        key='all_'+str(penalty) if not omit else 'omit_'+omit
        coeffs[key]={k:fit_secondary(group,x,penalty) for k,x in dict(VIEWS,levels=['A','B']).items()}
    return coeffs
def report():
    coeffs=obj(B/'sensitivity_weights.json')
    assert settings()==coeffs
    verify(obj(B/'analysis_lock.json'))
    out={}
    for m in MODELS:
        _,rows=ledger(m)
        blocks={}
        for group,specs in coeffs.items():
            pred={k:np.array([forecast(r,spec) for r in rows]) for k,spec in specs.items()}
            if group=='all_2.0':
                for k in VIEWS:assert np.allclose(pred[k],[r[k] for r in rows],atol=1e-10,rtol=0)
            tab={}
            for scenario,arms in GROUPS.items():
                y=np.array([sum(r[p+'_opposite'] for p in arms)/2 for r in rows])
                loss={k:float((-y*np.log(p)-(1-y)*np.log1p(-p)).mean()) for k,p in pred.items()}
                tab[scenario]=dict(loss=loss,history_gain=loss['latest']-loss['trajectory'],levels_gain=loss['latest']-loss['levels'])
            blocks[group]=tab
        examples=obj(B/'packs.json')
        hits={}
        for s in read(B/'sentences.jsonl'):
            hits[s['id']]=[k for k,v in examples.items() if k in ARMS and any(re.search(r'\b'+re.escape(s['cue'])+r'\b',line.split('|')[0],re.I) for line in v)]
        out[m]=dict(variants=blocks,excluded_cues={r['id']:hits[r['id']] for r in rows if hits[r['id']]},
                    without_reused_cues=compare([r for r in rows if not hits[r['id']]],GROUPS['gaming']),
                    without_bishop=compare([r for r in rows if r['term']!='bishop'],GROUPS['gaming']))
    return out
if __name__=='__main__':
    if sys.argv[1:]==['--seal']:
        assert not (B/'prediction_lock.json').exists() and not list(B.glob('*_test_run*'))
        put(B/'sensitivity_weights.json',settings())
        put(B/'analysis_lock.json',dict(utc=now(),
             scope='Supplement prepared during early generation. Auxiliary analyses do not change the primary rule.',
             files=[info(B/f) for f in ('analysis.py','crosscheck.py','validate.py','robustness.py','sensitivity_weights.json','supplement_plan.md')]))
    else:
        x=report();dest=B/'sensitivity.json'
        if dest.exists():assert obj(dest)==x
        else:put(dest,x)
        print('Sensitivity checked',list(x))
