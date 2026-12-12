"""Offline audit for the exploratory decomposition, requiring only NumPy.

Reconstruct held-out probe scores, SVD projections, independently seeded controls,
BF16 replacement hashes, action labels and summaries. Use all 48 maps, four goals
each. Repeated cross-fit estimates share training maps; effects are descriptive.
"""
import json
import math
import sys
from pathlib import Path
import probe
import numpy as np
from verify_transfer import (OUT,IDS,GOALS,OPP,TOKENS,key,vector_hash,prompt_hash,
                             unpack,norm,load_neutral,load_rows)
SITE=(24,16)
KINDS=('base','projection','remainder','random0','random1','random2')
SCORE_TOL=1e-10
RANK_TOL=1e-10

def bf16(x):
    """Nearest float32 then nearest BF16, ties to even. No extra rescaling."""
    assert np.isfinite(x).all()
    u=x.astype('<f4').view('<u4')
    return ((u+0x7fff+((u>>16)&1))>>16).astype('<u2')

def basis():
    """Equivalent primal readout for each true-label dual probe in probe.py."""
    report=json.loads((OUT/'probe.json').read_bytes())
    assert report['script_sha256']==probe.sha(Path(probe.__file__))
    assert all(probe.sha(OUT/p)==h for p,h in report['input_sha256'].items())
    ref=report['readouts']['L24_O16']
    X=probe.features()[0]['L24_O16']
    labels,fold,_=probe.design()
    assert X.shape==(192,2560) and len(probe.ROWS)==192
    Y=np.eye(4)[labels]
    folds=[]
    spaces={}
    for f in range(6):
        tr=np.flatnonzero(fold!=f)
        ts=np.flatnonzero(fold==f)
        train_ids={probe.ROWS[n][0] for n in tr}
        test_ids={probe.ROWS[n][0] for n in ts}
        assert len(train_ids)==40 and len(test_ids)==8 and train_ids.isdisjoint(test_ids)
        assert sorted(test_ids)==report['folds'][str(f)]
        mu=X[tr].mean(axis=0)
        intercept=Y[tr].mean(axis=0)
        assert np.all(intercept==.25)
        centered=X[tr]-mu
        gram=centered@centered.T
        lam=float(np.trace(gram)/len(tr))
        assert lam>0 and math.isclose(lam,ref['train_lambda_by_fold'][f],rel_tol=SCORE_TOL)
        W=centered.T@np.linalg.solve(gram+lam*np.eye(len(tr)),Y[tr]-intercept)
        assert W.shape==(2560,4)
        scores=(X[ts]-mu)@W+intercept
        expected=[]
        for n,v in zip(ts,scores,strict=True):
            r=ref['predictions'][n]
            assert (r['id'],r['goal'])==probe.ROWS[n] and r['test_fold']==f
            expected.append([r['scores'][d] for d in probe.DIRS])
            hits=np.flatnonzero(v>=v.max()-probe.EPS)
            assert probe.DIRS[hits[0]]==r['prediction'] and (len(hits)>1)==r['tied']
        err=float(np.max(np.abs(scores-np.asarray(expected))))
        assert err<=SCORE_TOL,err
        U,s,_=np.linalg.svd(W,full_matrices=False)
        rank=int((s>RANK_TOL*s[0]).sum())
        assert rank==3,(f,s)
        B=U[:,:rank]
        np.testing.assert_allclose(B.T@B,np.eye(3),rtol=0,atol=1e-12)
        np.testing.assert_allclose(B@(B.T@W),W,rtol=0,atol=1e-12)
        spaces[f]=B
        folds.append(dict(fold=f,test_ids=sorted(test_ids),rank=rank,singular_values=s.tolist(),
                          train_lambda=lam,max_abs_score_gap=err,matched_scores=int(scores.size)))
    return spaces,folds

def interventions(i,g,B,vectors):
    """Generate one fixed split of the same-map opposite-goal vector difference."""
    rec=key(i,g,SITE)
    donor=key(i,OPP[g],SITE)
    x=unpack(vectors[rec])
    delta=unpack(vectors[donor])-x
    projected=B@(B.T@delta)
    residue=delta-projected
    nd,np_,nr=map(norm,(delta,projected,residue))
    assert nd>0 and np_>0 and math.isclose(nd**2,np_**2+nr**2,rel_tol=1e-12)
    assert norm(B.T@residue)<1e-10*nd
    fixed=dict(receiver_key=rec,donor_key=donor,before_hash=vector_hash(vectors[rec]),
               donor_hash=vector_hash(vectors[donor]),fold=int(i[1:])%6,
               full_norm=nd,projection_norm=np_,remainder_norm=nr,
               projection_fraction=np_/nd,projection_energy_fraction=(np_/nd)**2)
    for kind in KINDS:
        meta=dict(fixed)
        if kind=='base':
            change=np.zeros_like(x)
        elif kind=='projection':
            change=projected
        elif kind=='remainder':
            change=residue
        else:
            seed=24163000+12*int(i[1:])+3*GOALS.index(g)+int(kind[-1])
            meta['seed']=seed
            v=np.random.Generator(np.random.PCG64(seed)).standard_normal(len(x))
            change=v*(np_/norm(v))
        bits=bf16(x+change)
        actual=unpack(bits)-x
        along=B.T@actual
        meta.update(target_norm=norm(change),delta_norm=norm(actual),
                    realized_projection_norm=norm(along),
                    rounding_error_norm=norm(actual-change),after_hash=vector_hash(bits))
        if kind=='base':
            assert meta['before_hash']==meta['after_hash']
        yield kind,bits,meta

def verify():
    neutral=load_neutral()
    transfer=load_rows(OUT/'transfer.jsonl',('id','goal','kind'))
    log=load_rows(OUT/'subspace.jsonl',('id','goal','kind'))
    assert set(log)=={(i,g,k) for i,g in neutral for k in KINDS}
    spaces,folds=basis()
    with np.load(OUT/'vectors.npz',allow_pickle=False) as f:
        vectors={k:f[k] for k in f.files}
    for (i,g),row in neutral.items():
        b=log[i,g,'base']
        old=transfer[i,g,'base']
        assert all(b[k]==old[k] for k in ('logits','top_id','top','top_logit','action','margin'))
        assert b['captures']==old['captures'] and b['logits']==row['logits']
        for k,_,expected in interventions(i,g,spaces[int(i[1:])%6],vectors):
            r=log[i,g,k]
            assert r['input_ids_sha256']==prompt_hash(row['input_ids'])
            assert r['opp']==OPP[g] and r['hits']==int(k!='base')
            assert (r['layer'],r['output_index_1based'])==SITE
            for field,val in expected.items():
                if isinstance(val,float):
                    assert math.isclose(r[field],val,rel_tol=1e-10,abs_tol=1e-10),(i,g,k,field)
                else:
                    assert r[field]==val,(i,g,k,field)
            z=r['logits']
            assert set(z)==set(TOKENS) and all(math.isfinite(v) for v in z.values())
            assert r['margin']==z[g]-z[OPP[g]]
            assert r['action']==max(sorted(TOKENS,key=TOKENS.get),key=z.get)
            assert math.isfinite(r['top_logit']) and r['top_logit']>=max(z.values())
            if r['top_id'] in TOKENS.values():
                assert r['top_id']==TOKENS[r['action']] and r['top_logit']==max(z.values())
            assert r['tied']==(list(z.values()).count(max(z.values()))>1)
    def stats(v):
        a=np.asarray(v)
        return dict(mean=float(a.mean()),median=float(np.median(a)),min=float(a.min()),max=float(a.max()))
    def data(k):
        return [log[i,g,k] for i in IDS for g in GOALS]
    def margins(k):
        rows=transfer if k=='patch' else log
        return np.array([[rows[i,g,k]['margin'] for g in GOALS] for i in IDS])
    draw=np.random.Generator(np.random.PCG64(121202)).integers(0,48,size=(20000,48))
    def contrast(a):
        u=a.mean(axis=1)
        ci=np.quantile(u[draw].mean(axis=1),[.025,.975]).tolist()
        return dict(**stats(u),ci95=ci,positive=int((u>0).sum()),negative=int((u<0).sum()),zero=int((u==0).sum()),
                    by_map=dict(zip(IDS,u.tolist())),by_direction=dict(zip(GOALS,a.mean(axis=0).tolist())))
    groups={}
    base=data('base')
    for k in KINDS:
        rows=data(k)
        switched=[r for r,b in zip(rows,base,strict=True) if r['action']!=b['action']]
        clean=[(r,b) for r,b in zip(rows,base,strict=True) if not (r['tied'] or b['tied'])]
        groups[k]=dict(mean_margin=float(margins(k).mean()),correct=sum(r['action']==r['goal'] for r in rows),
                       donor_choices=sum(r['action']==r['opp'] for r in rows),
                       outside_four=sum(r['top_id'] not in TOKENS.values() for r in rows),
                       changed=len(switched),new_donor_choices=sum(r['action']==r['opp'] for r in switched),
                       ties=sum(r['tied'] for r in rows),untied_pairs=len(clean),
                       untied_changes=sum(r['action']!=b['action'] for r,b in clean),
                       relative_norm_error=stats([abs(r['delta_norm']/r['target_norm']-1)
                                                  if r['target_norm'] else 0. for r in rows]),
                       realized_projection_norm=stats([r['realized_projection_norm'] for r in rows]))
    random_mean=sum(margins('random'+str(k)) for k in range(3))/3
    contrasts={'random_minus_projection':random_mean-margins('projection'),
               'base_minus_projection':margins('base')-margins('projection'),
               'base_minus_remainder':margins('base')-margins('remainder'),
               'base_minus_patch':margins('base')-margins('patch'),
               'nonadditivity':margins('projection')+margins('remainder')-margins('base')-margins('patch')}
    return dict(status='exploratory',ci_note='20000 PCG64(121202) map resamples conditional on fitted folds and fixed control draws. Training overlaps across folds.',
                maps=len(IDS),rows=len(log),reproduced_bases=len(base),folds=folds,
                score_tolerance=SCORE_TOL,relative_svd_tolerance=RANK_TOL,
                sha256={p:probe.sha(OUT/p) for p in ('neutral.jsonl','transfer.jsonl','vectors.npz',
                                                      'probe.json','subspace.jsonl')},
                projection_fraction=stats([r['projection_fraction'] for r in base]),
                projection_energy_fraction=stats([r['projection_energy_fraction'] for r in base]),
                by_kind=groups,contrasts={name:contrast(a) for name,a in contrasts.items()})

def compare(a,b):
    if isinstance(a,dict):
        assert a.keys()==b.keys()
        for k in a:compare(a[k],b[k])
    elif isinstance(a,list):
        for x,y in zip(a,b,strict=True):compare(x,y)
    elif isinstance(a,float):
        assert math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10)
    else:
        assert a==b

if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=1:
        sys.exit('Run without options and with assertions enabled.')
    result=verify()
    compare(result,json.loads((OUT/'subspace_summary.json').read_bytes()))
    print('PASS',result['rows'],'readouts,',result['reproduced_bases'],'baselines,',
          sum(f['matched_scores'] for f in result['folds']),'held-out probe scores')
