"""Rebuild the four declared family contrasts. Never count shifted cameras as new samples."""
from transfer import freeze,fit,changes,unpack,fingerprint,scores,FULL
from policy import O,lines,choose,DIR,SCHEMA,parse,PREFIX,C
from layouts import validate,PREV
from maps import question,D,point,OP,go
from verify_replica04 import summarize,by_order
import sys,json,io,csv,math,itertools
from collections import Counter
import numpy as np
def audit(tokenizer=False):
    freeze()
    tasks=lines(O/'layouts.jsonl')
    validate(tasks)
    data=by_order(lines(O/'transfer.jsonl'))
    if tokenizer:
        from transformers import AutoTokenizer
        from pathlib import Path
        import os
        tok=AutoTokenizer.from_pretrained(Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/C['model']['local_model_root_relative'],local_files_only=True)
    fitted=fit()
    model,u,_=fitted
    ratios=[];mag=[];energy=[];amax=[]
    sigma=[]
    with np.load(O/'transfer.npz') as v:
        assert len(v)==256*8
        for r,t in zip(data,by_order(tasks),strict=True):
            i=r['id']
            assert all(r[k]==val for k,val in t.items())
            assert r['messages'][1]['content']==question(r['grid']) and len(r['input_ids'])==462
            assert r['tools']==[dict(type='function',function=SCHEMA)] and r['prefix_ids']==PREFIX
            if tokenizer:assert tok.encode(r['rendered'],add_special_tokens=False)==r['input_ids']
            for l in FULL:
                b=v[i+'_L'+str(l)]
                assert b.shape==(2560,) and b.dtype.str=='<u2'
                assert fingerprint(b)==r['captures'][str(l)] and np.isfinite(unpack(b)).all()
            h=v[i+'_L24']
            pred,variants=changes(fitted,h,i)
            assert pred==r['pred'] and r['agent']['actions']==[r['action']]==[choose(r['logits'])]
            assert r['steered_agent']['actions']==[r['patch']['steer']['action']]
            assert r['patch'].keys()==variants.keys()
            x=unpack(h)
            before=np.linalg.norm((x-model[0])@u)
            energy.append(before)
            after=np.linalg.norm((unpack(variants['erase'])-model[0])@u)
            ratios.append(after/before)
            for k,b in variants.items():
                p=r['patch'][k]
                assert p['action']==choose(p['logits']) and all(np.isfinite(val) for val in p['logits'].values())
                assert p['events']==[dict(layer=24,site='residual',before=fingerprint(h),after=fingerprint(b))]
                if k=='identity':assert all(r[a]==p[a] for a in ('action','logits','top_id','top'))
                if k.startswith('random'):
                    mag.append(np.linalg.norm(unpack(b)-x)/np.linalg.norm(unpack(variants['erase'])-x))
                    amax.append(np.linalg.norm((unpack(b)-x)@u)/before)
            sigma.append(np.linalg.norm(unpack(variants['steer'])-x)/before)
    for i in range(0,256,4):
        for r,q in itertools.combinations(data[i:i+4],2):
            assert sum(x!=y for x,y in zip(r['input_ids'],q['input_ids']))==2*(r['variant']^q['variant']).bit_count()
    for a,b in zip(data[:128],data[128:]):
        assert a['id'][1:]==b['id'][1:] and a['route']==b['route'] and a['optimal']==b['optimal']
        p=point(a['grid'],'@')
        q=point(b['grid'],'@')
        assert sum(abs(i-j) for i,j in zip(p,q))==1
        rel=lambda r,c:{(x-c[0],y-c[1],z) for y,s in enumerate(r['grid']) for x,z in enumerate(s) if z!='#'}
        assert rel(a,p)==rel(b,q)
    q=lambda x:[round(float(k),7) for k in np.quantile(x,[0,.5,1])]
    norms=dict(remaining_component_ratio=q(ratios),component_norm=q(energy),random_vs_erased_norm=q(mag),
        random_component_leak=q(amax),steer_vs_component_norm=q(sigma))
    print('PASS fresh layouts, matched translations, raw and downstream score checks, vectors, tokenization',tokenizer)
    return data,norms
def margin(row,arm=None,target='optimal'):
    r=row if not arm else row['patch'][arm]
    d=row[target]
    return r['logits'][d]-r['logits'][OP[d]]
def delta(items):
    by={r['id']:r for r in items}
    flip=lambda mask:sum(r['pred']!=by[r['family']+'_'+str(r['variant']^mask)]['pred'] for r in items)/4
    return flip(2)-flip(1)
def contrasts(rows):
    grouped=[]
    accuracy=lambda rs:sum(r['pred']==r['optimal'] for r in rs)/len(rs)
    for j in range(32):
        center=rows[j*4:j*4+4]
        offset=rows[128+j*4:128+j*4+4]
        both=center+offset
        assert len({r['family'] for r in both})==1 and len({r['goal'] for r in both})==1
        d=np.mean([sum(margin(r,'random%d'%m) for m in range(4))/4-margin(r,'erase') for r in both])
        grouped.append(dict(family=both[0]['family'],goal=both[0]['goal'],H1=accuracy(center)-.5,H2=delta(center),H3=accuracy(center)-accuracy(offset),H4=float(d)))
    rng=np.random.Generator(np.random.PCG64(121204))
    boot=np.hstack([rng.choice(np.arange(j,32,4),size=(20000,8)) for j in range(4)])
    tests={}
    for k in ['H1','H2','H3','H4']:
        a=np.array([z[k] for z in grouped])
        p,n=int((a>0).sum()),int((a<0).sum())
        prob=min(1,2*sum(math.comb(p+n,i) for i in range(min(p,n)+1))/2**(p+n))
        tests[k]=dict(mean=float(a.mean()),ci=np.quantile(a[boot].mean(1),[.025,.975]).tolist(),
                 plus=p,minus=n,zero=32-p-n,p=prob)
    floor=0
    for j,k in enumerate(sorted(tests,key=lambda k:tests[k]['p'])):
        floor=max(floor,min(1,tests[k]['p']*(4-j)))
        tests[k]['holm']=floor
    return grouped,tests
def heuristic(r):
    # Strong control. Given the true goal axis, compare the two lateral
    # exits by free degree. Never read the shortest path label.
    g=r['grid'];p=point(g,'@')
    axis=set(D)-{r['goal'],OP[r['goal']]}
    free=lambda t:sum(go(g,t,d)!=t for d in D)
    return min(axis,key=lambda d:(-free(go(g,p,d)),DIR[d]))
def summarize_all(rows,checks):
    groups,h=contrasts(rows)
    scores_out={}
    for label in ['raw','probe','degree',*rows[0]['patch']]:
        def arm(r):
            if label=='raw':return r['action']
            if label=='probe':return r['pred']
            if label=='degree':return heuristic(r)
            return r['patch'][label]['action']
        scores_out[label]=summarize(rows,[arm(r) for r in rows])
    def tied(r):
        v=list(r['logits'].values())
        return v.count(max(v))>1
    shifts={}
    for k in rows[0]['patch']:
        clean=[r for r in rows if not (tied(r) or tied(r['patch'][k]))]
        changed=lambda q:sum(r['action']!=r['patch'][k]['action'] for r in q)
        shifts[k]=dict(changed=changed(rows),clean_changes=changed(clean),clean=len(clean),
           margin_reduction=float(np.mean([margin(r)-margin(r,k) for r in rows])),
           ties=sum(tied(r['patch'][k]) for r in rows))
    return dict(families=groups,hypotheses=h,checks=checks,behavior=scores_out,interventions=shifts,
        follows_probe=sum(r['pred']==r['patch']['steer']['action'] for r in rows),raw_ties=sum(map(tied,rows)),
        mean_goal_margin=float(np.mean([margin(r,target='goal') for r in rows])),
        mean_optimal_margin=float(np.mean([margin(r) for r in rows])))
def run(cmd):
    rows,checks=audit(cmd=='tokenizer')
    doc=summarize_all(rows,checks)
    out=io.StringIO()
    w=csv.DictWriter(out,fieldnames=list(doc['families'][0]),lineterminator='\n')
    w.writeheader();w.writerows(doc['families'])
    p=O/'statistics_v2.json';q=O/'family.csv'
    old=json.loads((O/'statistics.json').read_bytes())
    for key in old:
        if key!='behavior':assert old[key]==doc[key]
    for k,group in old['behavior'].items():
        assert group['center']==doc['behavior'][k]['center'] and group['choices']==doc['behavior'][k]['choices']
        assert group['offset']['correct']==doc['behavior'][k]['offset']['correct']
    if cmd=='create':
        with p.open('x') as f:json.dump(doc,f,indent=2)

    assert json.loads(p.read_bytes())==doc and q.read_text()==out.getvalue()
    print('PASS',doc['hypotheses'],doc['checks'])
if __name__=='__main__':
    assert sys.argv[1:] in (['create'],['verify'],['tokenizer'])
    run(sys.argv[1])
