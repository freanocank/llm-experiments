"""Reconstruct the development selection and audit causal readouts without MLX.

One unit is an independent family of four counterfactual detour prompts. The
score is optimal-first-action logit minus the opposite action logit. Transfer
is measured by a reduction in this margin. Positive values favor the donor.
"""
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np

OUT=Path(__file__).resolve().parents[1]/'outputs'
CONFIG=json.loads((OUT.parent/'inputs/config.json').read_bytes())
TOKENS=CONFIG['direction_ids']
OPP=dict(north='south',south='north',west='east',east='west')
FULL=tuple(range(4,33,4))
HEADS=tuple('h%02d'%k for k in range(1,17))
SITES=('heads','attn','mlp','residual')
BOOT_SEED=121203

def digest(x):
    return hashlib.sha256(x).hexdigest()

def token_hash(ids):
    return digest(json.dumps(ids,separators=(',',':')).encode())

def vecname(item,layer,site):
    return f'{item}_L{layer:02d}_{site}'

def paths(stage,out=OUT):
    assert stage in ('dev','test')
    return tuple(out/f'localize_{stage}{suffix}' for suffix in ('.jsonl','_vectors.npz','_summary.json'))

def source(stage,out=OUT):
    families=tuple(f'{stage[0]}{i:02d}' for i in range(16 if stage=='dev' else 32))
    raw=[json.loads(line) for line in (out/(stage+'.jsonl')).read_text().splitlines()]
    assert len(raw)==6*len(families) and len({r['id'] for r in raw})==len(raw)
    items={r['id']:r for r in raw if r['condition']=='detour'}
    index={(r['family'],r['goal'],r['optimal']):i for i,r in items.items()}
    assert len(index)==len(items)==4*len(families)
    donors={}
    for j,f in enumerate(families):
        for g in (('north','south') if j%2==0 else ('east','west')):
            for a in set(TOKENS)-{g,OPP[g]}:
                i=index[f,g,a]
                d=index[f,g,OPP[a]]
                assert items[i]['input_ids']!=items[d]['input_ids']
                assert items[i]['prefix_ids']==CONFIG['prefix_ids']
                donors[i]=d
    assert len(donors)==len(items)
    return families,items,donors

def plan(stage,choice):
    arms={'base':[],'identity':[(4,'h01'),(32,'mlp')],'last':[(32,'residual')]}
    if stage=='dev':
        for layer in FULL:
            for name in HEADS+('attn','mlp'):
                arms[f'L{layer:02d}_{name}']=[(layer,name)]
    else:
        head=tuple(choice['head'])
        low=tuple(choice['low'])
        mlp=tuple(choice['mlp'])
        assert low[0]==head[0] and low!=head
        arms.update(identity=[head,mlp],head=[head],low=[low],mlp=[mlp],
                    attn=[(head[0],'attn')],joint=[head,mlp],joint_low=[low,mlp],
                    residual24=[(24,'residual')])
    return arms

def select(arms,metrics):
    # The sort order of ties does not depend on iteration or test values.
    def candidates(names):
        return [(metrics[k]['effect']['mean'],sites[0][0],sites[0][1])
                for k,sites in arms.items() if k.startswith('L') and sites[0][1] in names]
    heads=candidates(HEADS)
    mlps=candidates(('mlp',))
    assert len(heads)==128 and len(mlps)==8
    def winner(pool):
        return min(pool,key=lambda a:(-a[0],a[1],a[2]))
    _,layer,h=winner(heads)
    _,other,m=winner(mlps)
    low=min((abs(val),name) for val,l,name in heads if l==layer and name!=h)[1]
    return dict(head=[layer,h],low=[layer,low],mlp=[other,m])

def saved_selection(out=OUT):
    path=paths('dev',out)[2]
    return json.loads(path.read_bytes())['choice']

def verify(stage,out=OUT):
    families,items,donors=source(stage,out)
    choice=None if stage=='dev' else saved_selection(out)
    arms=plan(stage,choice)
    ledger,vfile,_=paths(stage,out)
    with np.load(vfile,allow_pickle=False) as f:
        v={k:f[k] for k in f.files}
        assert len(v)==len(f.files)
    vh={}
    for item in items:
        for l in FULL:
            for s in SITES:
                k=vecname(item,l,s)
                a=v[k]
                assert a.dtype==np.dtype('<u2') and a.shape==((4096,) if s=='heads' else (2560,))
                assert np.isfinite((a.astype('<u4')<<16).view('<f4')).all()
                vh[item,l,s]=digest(a.tobytes())
                if s=='heads':
                    for j,h in enumerate(HEADS):
                        vh[item,l,h]=digest(a[j*256:(j+1)*256].tobytes())
    assert len(v)==32*len(items)
    results={}
    for line in ledger.read_text().splitlines():
        row=json.loads(line)
        item,k=row['id'],row['kind']
        assert (item,k) not in results
        results[item,k]=row
    assert set(results)=={(i,k) for i in items for k in arms}
    for i,r in items.items():
        base=results[i,'base']
        other=donors[i]
        assert all(base[t]==r[t] for t in ('logits','action','top','top_id')),(i,'policy')
        assert base['captures']=={vecname(i,l,s):vh[i,l,s] for l in FULL for s in SITES}
        assert base['input_ids_sha256']==token_hash(r['input_ids'])
        for k,sites in arms.items():
            x=results[i,k]
            assert x['output_index_1based']==16 and all(x[z]==r[z] for z in ('family','goal','optimal'))
            assert x['opp']==OPP[r['optimal']] and x['paired_id']==other
            assert x['input_ids_sha256']==base['input_ids_sha256']
            z=x['logits']
            assert set(z)==set(TOKENS) and all(math.isfinite(a) for a in z.values())
            assert x['action']==max(sorted(TOKENS,key=TOKENS.get),key=z.get)
            assert x['margin']==z[x['optimal']]-z[x['opp']]
            assert x['tied']==(list(z.values()).count(max(z.values()))>1)
            assert math.isfinite(x['top_logit']) and x['top_logit']>=max(z.values())
            if x['top_id'] in TOKENS.values():
                assert x['top_logit']==max(z.values()) and x['top_id']==TOKENS[x['action']]
            ev=x['events']
            assert len(ev)==len(sites) and {(a['layer'],a['site']) for a in ev}==set(sites)
            assert [a['layer'] for a in ev]==sorted(l for l,s in sites)
            for j,a in enumerate(ev):
                l,s=a['layer'],a['site']
                assert a['after']==vh[i if k=='identity' else other,l,s]
                # Later sites of a joint intervention can inherit altered input.
                if j==0 or k=='identity':
                    assert a['before']==vh[i,l,s],(i,k,l,s)
            if k in ('identity','last'):
                ref=base if k=='identity' else results[other,'base']
                assert all(x[t]==ref[t] for t in ('logits','action','top','top_id','top_logit')),(i,k)
    keys=sorted(items,key=lambda i:(items[i]['family'],i))
    assert [items[i]['family'] for i in keys]==[f for f in families for _ in range(4)]
    if stage=='test':
        rng=np.random.Generator(np.random.PCG64(BOOT_SEED))
        draw=np.hstack([rng.choice(np.arange(t,len(families),2),size=(20000,len(families)//2)) for t in (0,1)])
    def summarize(delta):
        u=np.array(delta,dtype=float).reshape(len(families),4).mean(axis=1)
        stats=dict(mean=float(u.mean()),median=float(np.median(u)),positive=int((u>0).sum()),
                   negative=int((u<0).sum()),zero=int((u==0).sum()),by_family=dict(zip(families,u.tolist())))
        if stage=='test':
            stats['ci95']=np.quantile(u[draw].mean(axis=1),[.025,.975]).tolist()
        return stats
    metrics={}
    def difference(a,b):
        return summarize([results[i,a]['margin']-results[i,b]['margin'] for i in keys])
    for k in arms:
        rows=[results[i,k] for i in keys]
        pairs=[(results[i,'base'],results[i,k]) for i in keys]
        changed=[r for b,r in pairs if r['action']!=b['action']]
        untied=[(b,r) for b,r in pairs if not (r['tied'] or b['tied'])]
        metrics[k]=dict(effect=difference('base',k),changed=len(changed),
            untied_pairs=len(untied),untied_changes=sum(b['action']!=r['action'] for b,r in untied),
            new_donor_choices=sum(r['action']==r['opp'] for r in changed),
            donor_choices=sum(r['action']==r['opp'] for r in rows),
            optimal_choices=sum(r['action']==r['optimal'] for r in rows),ties=sum(r['tied'] for r in rows),
            outside_four=sum(r['top_id'] not in TOKENS.values() for r in rows))
    contrasts={}
    inputs=[out/f'{stage}.jsonl',ledger,vfile]
    if stage=='dev':
        choice=select(arms,metrics)
    else:
        inputs.append(paths('dev',out)[2])
        contrasts=dict(head_minus_low=difference('low','head'),joint_minus_joint_low=difference('joint_low','joint'),
                       joint_minus_head=difference('head','joint'),joint_minus_mlp=difference('mlp','joint'),
                       nonadditivity=summarize([results[i,'head']['margin']+results[i,'mlp']['margin']
                                                -results[i,'base']['margin']-results[i,'joint']['margin'] for i in keys]))
    return dict(stage=stage,choice=choice,families=len(families),baselines=len(items),vectors=len(v),
                readouts=len(results),max_absolute_logit_gap=0,metrics=metrics,contrasts=contrasts,
                sha256={p.name:digest(p.read_bytes()) for p in inputs})

if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['dev'],['test']):
        sys.exit('Specify dev or test without -O.')
    stage=sys.argv[1]
    report=verify(stage)
    assert report==json.loads(paths(stage)[2].read_bytes())
    print('PASS',stage,report['families'],'families,',report['baselines'],'bases,',
          report['readouts'],'readouts,',report['vectors'],'vectors',report['choice'])
