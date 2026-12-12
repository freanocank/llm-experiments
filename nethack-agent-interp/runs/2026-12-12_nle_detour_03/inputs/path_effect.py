"""Exploratory blocked-path comparison at O16 on the held-out detours.

Apply the selected L20 MLP donor alone. Independently clamp L28 head 04 or
its same-layer control head 10 to the receiving example's pre-treatment value.
The controlled contrast is a change in the observed effect in this intervention
context. Other routes, downstream interactions and BF16 rounding remain.
"""
from datetime import datetime,timezone
import json
import math
from pathlib import Path
import sys
import time
import numpy as np
from lock import check,sha
from verify_localize import (OUT,OPP,TOKENS,BOOT_SEED,digest,token_hash,
                             source,saved_selection,vecname,paths,verify)

ROOT=OUT.parent
LOCK=ROOT/'path-effect-lock.json'
LEDGER=OUT/'path_effect.jsonl'
VECTORS=OUT/'path_effect_vectors.npz'
SUMMARY=OUT/'path_effect_summary.json'
EXPECTED={'head':[28,'h04'],'low':[28,'h10'],'mlp':[20,'mlp']}
ARMS={'base':None,'early':None,'clamp':'head','clamp_low':'low'}
FIELDS=('logits','top_id','top_logit','top','action','margin','tied')
METHOD=('After development selection. Hold the L20 MLP donor fixed and restore the '
        'post-gate, pre-o_proj activity of a single L28 head to the untreated '
        'recipient. Positive m(clamp) - m(early) means less transfer toward the '
        'donor under clamping. Compare with the same control on the low-score head. '
        'Family units, axis-stratified descriptive 95% percentile intervals only.')

def validate_lock(freeze=False):
    check('select')
    assert saved_selection()==EXPECTED
    targets=[ROOT/'select-lock.json',Path(__file__).resolve(),OUT/'test.jsonl',OUT/'states.npz',*paths('test')]
    hashes={str(p.relative_to(ROOT)):sha(p) for p in targets}
    if freeze:
        assert not any(p.exists() for p in (LEDGER,VECTORS,SUMMARY))
        assert verify('test')==json.loads(paths('test')[2].read_bytes())
        with LOCK.open('x') as f:
            print(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),files=hashes,
                                  choice=EXPECTED,method=METHOD),indent=2),file=f)
    receipt=json.loads(LOCK.read_bytes())
    assert receipt['files']==hashes and receipt['choice']==EXPECTED and receipt['method']==METHOD
    print('PASS',LOCK.name,receipt['utc'],sha(LOCK),flush=True)

def index(path):
    rows={}
    for s in path.read_text().splitlines():
        r=json.loads(s)
        k=r['id'],r['kind']
        assert k not in rows
        rows[k]=r
    return rows

def run():
    from localize import Replay,bits
    import mlx.core as mx
    assert not any(p.exists() for p in (LEDGER,VECTORS,SUMMARY))
    assert mx.metal.is_available() and mx.default_device().type==mx.gpu
    families,items,donors=source('test')
    old=index(paths('test')[0])
    clock=time.monotonic()
    held={}
    with Replay() as model,LEDGER.open('x') as stream:
        def pair(a,b):
            state={}
            for i in (a,b):
                state[i]=model.base(items[i])
                for (l,s),v in state[i][1].items():
                    assert digest(bits(v).tobytes())==old[i,'base']['captures'][vecname(i,l,s)]
            for i,j in ((a,b),(b,a)):
                r=items[i]
                layers,receiver=state[i]
                donor=state[j][1]
                for arm,selector in ARMS.items():
                    extra={}
                    if arm=='base':
                        v=model.net.embed_tokens.as_linear(model.net.norm(receiver[32,'residual']))[0,-1]
                        z={d:float(v[t].item()) for d,t in TOKENS.items()}
                        best=int(mx.argmax(v).item())
                        record=dict(logits=z,action=max(TOKENS,key=lambda d:(z[d],-TOKENS[d])),
                                    top_id=best,top=model.local.tok.decode([best]),top_logit=float(v[best].item()),
                                    events=[])
                    else:
                        replacements={(20,'mlp'):donor[20,'mlp']}
                        targets=[(20,'mlp')]
                        if selector:
                            # Each lookup by the Replay head hook selects exactly
                            # one 256-dimensional slice of the original receiver.
                            replacements[28,'heads']=receiver[28,'heads']
                            targets.append(tuple(EXPECTED[selector]))
                        record=model.run(layers,replacements,targets)
                        if selector:
                            changed,original=model.taps[targets[-1]]
                            name=i+'_'+arm+'_before'
                            held[name]=bits(changed)
                            ref='joint' if arm=='clamp' else 'joint_low'
                            assert digest(held[name].tobytes())==old[i,ref]['events'][1]['before']
                            assert digest(bits(original).tobytes())==old[i,selector]['events'][0]['before']
                            extra['before_key']=name
                    z=record['logits']
                    optimal=r['optimal']
                    entry=dict(id=i,family=r['family'],goal=r['goal'],optimal=optimal,opp=OPP[optimal],
                               output_index_1based=16,paired_id=j,input_ids_sha256=token_hash(r['input_ids']),
                               kind=arm,margin=z[optimal]-z[OPP[optimal]],
                               tied=list(z.values()).count(max(z.values()))>1,**record,**extra)
                    if not selector:
                        ref=old[i,'mlp' if arm=='early' else 'base']
                        assert all(entry[t]==ref[t] for t in FIELDS),(i,arm)
                    print(json.dumps(entry,ensure_ascii=False,allow_nan=False,separators=(',',':')),file=stream)

        for n,f in enumerate(families,1):
            for a,b in sorted((i,j) for i,j in donors.items() if items[i]['family']==f and i<j):
                pair(a,b)
            stream.flush()
            if n==1 or n%4==0:
                print('families',n,'of',len(families),'elapsed',round(time.monotonic()-clock,2),flush=True)
    with VECTORS.open('xb') as handle:
        np.savez(handle,**held)

def unpack(v):
    assert v.dtype==np.dtype('<u2') and v.shape==(256,)
    a=(v.astype('<u4')<<16).view('<f4').astype(np.float64)
    assert np.isfinite(a).all()
    return a

def audit():
    families,items,donors=source('test')
    out=index(LEDGER)
    old=index(paths('test')[0])
    assert set(out)=={(i,k) for i in items for k in ARMS}
    keys=sorted(items,key=lambda i:(items[i]['family'],i))
    assert [items[i]['family'] for i in keys]==[f for f in families for _ in range(4)]
    distances={'clamp':[],'clamp_low':[]}
    with np.load(VECTORS,allow_pickle=False) as saved,np.load(paths('test')[1],allow_pickle=False) as raw:
        assert set(saved.files)=={i+'_'+k+'_before' for i in keys for k in distances}
        for i in keys:
            row=items[i]
            heads=raw[vecname(i,28,'heads')]
            assert digest(heads.tobytes())==old[i,'base']['captures'][vecname(i,28,'heads')]
            for k,selector in ARMS.items():
                r=out[i,k]
                assert r['paired_id']==donors[i] and r['output_index_1based']==16
                assert r['input_ids_sha256']==token_hash(row['input_ids'])
                assert all(r[e]==row[e] for e in ('goal','optimal','family'))
                assert r['opp']==OPP[r['optimal']]
                z=r['logits']
                assert set(z)==set(TOKENS) and all(math.isfinite(v) for v in z.values())
                assert r['action']==max(sorted(TOKENS,key=TOKENS.get),key=z.get)
                assert r['margin']==z[r['optimal']]-z[r['opp']]
                assert r['tied']==(list(z.values()).count(max(z.values()))>1)
                assert math.isfinite(r['top_logit']) and r['top_logit']>=max(z.values())
                if r['top_id'] in TOKENS.values():
                    assert r['top_id']==TOKENS[r['action']] and r['top_logit']==max(z.values())
                if not selector:
                    ref=old[i,'base' if k=='base' else 'mlp']
                    assert all(r[t]==ref[t] for t in FIELDS+('events',))
                    continue
                first,last=r['events']
                assert first==old[i,'mlp']['events'][0]
                linked=old[i,'joint' if k=='clamp' else 'joint_low']['events']
                assert first==linked[0] and last['before']==linked[1]['before']
                assert [last['layer'],last['site']]==EXPECTED[selector]
                pos=256*(int(last['site'][1:])-1)
                original=heads[pos:pos+256]
                assert r['before_key']==i+'_'+k+'_before'
                incoming=saved[r['before_key']]
                assert digest(incoming.tobytes())==last['before']
                assert digest(original.tobytes())==last['after']==old[i,selector]['events'][0]['before']
                distances[k].append(math.sqrt(float(np.sum((unpack(incoming)-unpack(original))**2))))
    rng=np.random.Generator(np.random.PCG64(BOOT_SEED))
    draw=np.hstack([rng.choice(np.arange(t,32,2),size=(20000,16)) for t in (0,1)])
    def difference(a,b):
        d=np.array([out[i,a]['margin']-out[i,b]['margin'] for i in keys])
        u=d.reshape(32,4).mean(axis=1)
        return dict(mean=float(u.mean()),median=float(np.median(u)),
                    ci95=np.quantile(u[draw].mean(axis=1),[.025,.975]).tolist(),
                    positive=int((u>0).sum()),negative=int((u<0).sum()),zero=int((u==0).sum()),
                    cases_changed=int((d!=0).sum()),by_family=dict(zip(families,u.tolist())))
    stats={}
    for arm in ARMS:
        pairs=[(out[i,arm],out[i,'early']) for i in keys]
        clean=[(r,e) for r,e in pairs if not (r['tied'] or e['tied'])]
        stats[arm]=dict(mean_margin=sum(r['margin'] for r,e in pairs)/len(keys),
                        ties=sum(r['tied'] for r,e in pairs),
                        donor_choices=sum(r['action']==r['opp'] for r,e in pairs),
                        optimal_choices=sum(r['action']==r['optimal'] for r,e in pairs),
                        switches_vs_early=sum(r['action']!=e['action'] for r,e in pairs),
                        untied_pairs=len(clean),untied_switches=sum(r['action']!=e['action'] for r,e in clean),
                        outside_four=sum(r['top_id'] not in TOKENS.values() for r,e in pairs))
        if arm in distances:
            d=distances[arm]
            stats[arm].update(mean_clamp_norm=sum(d)/len(d),nonzero_clamps=sum(v>0 for v in d))
    return dict(method=METHOD,choice=EXPECTED,families=len(families),readouts=len(out),base_replicas=len(items),
                early_replicas=len(items),by_kind=stats,contrasts={
                    'early_total':difference('base','early'),
                    'head_clamp_change':difference('clamp','early'),
                    'low_clamp_change':difference('clamp_low','early'),
                    'head_minus_low':difference('clamp','clamp_low')},
                sha256={p.name:sha(p) for p in [LOCK,LEDGER,VECTORS]})

if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['freeze'],['run'],['verify']):
        sys.exit('Choose freeze, run, or verify with assertions enabled.')
    mode=sys.argv[1]
    validate_lock(mode=='freeze')
    if mode=='run':
        run()
        with SUMMARY.open('x') as f:
            print(json.dumps(audit(),allow_nan=False,indent=2),file=f)
    if mode!='freeze':
        result=audit()
        assert result==json.loads(SUMMARY.read_bytes())
        print('PASS',result['readouts'],'readouts,',result['base_replicas'],'base and',
              result['early_replicas'],'MLP replications')
