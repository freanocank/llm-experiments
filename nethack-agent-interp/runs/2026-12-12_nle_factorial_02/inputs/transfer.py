"""Paired residual replacements on pre-recorded dsh prompts. No game calls.

Each O17 direction readout conditions on all original input tokens plus O1..16.
Layer and output positions are one-based. Only one block's returned residual at
one output token is changed. Recipient KV, recurrent and RoPE states are reset
from immutable pre-intervention snapshots, including for O10 contrasts.
"""
from copy import deepcopy
import json
import sys
import time
import numpy as np
from policy import Local,choose,DIR,PREFIX
from verify_transfer import (OUT,IDS,GOALS,OPP,TOKENS,POINTS,SITES,key,source,
    prompt_hash,vector_hash,distance,noise,load_neutral,verify)

def run(rows,out=OUT,ids=IDS):
    import mlx.core as mx
    assert mx.metal.is_available() and mx.default_device().type==mx.gpu
    assert DIR==TOKENS
    start=time.monotonic()
    local=Local()
    lm=local.model.language_model
    layers=lm.model.layers
    depth={id(layer):j for j,layer in enumerate(layers,1)}
    cls=type(layers[0])
    assert len(depth)==32 and all(type(layer) is cls for layer in layers)
    original=cls.__call__
    vectors={}
    pos=hits=0
    kind='base'
    details={}
    replacement=None

    def raw(v):
        assert v.shape==(1,1,2560) and v.dtype==mx.bfloat16
        return np.asarray(v.view(mx.uint16),dtype='<u2').reshape(2560).copy()

    def hook(layer,*args,**kwargs):
        nonlocal hits
        hidden=original(layer,*args,**kwargs)
        site=(depth[id(layer)],pos)
        if kind=='base' and site in POINTS:
            name=key(i,g,site)
            assert name not in vectors
            vectors[name]=raw(hidden)
        elif kind!='base' and site==SITES[kind]:
            hits+=1
            before=raw(hidden)
            after=raw(replacement)
            assert np.array_equal(before,vectors[details['receiver_key']])
            details.update(before_hash=vector_hash(before),after_hash=vector_hash(after),
                           delta_norm=distance(before,after))
            return replacement
        return hidden

    def prefill(row):
        nonlocal pos
        pos=0
        lm._position_ids=None
        lm._rope_deltas=None
        assert local.tok.encode(row['rendered'],add_special_tokens=False)==row['input_ids']
        x=mx.array([row['input_ids']])
        emb=local.model.get_input_embeddings(x)
        cache=lm.make_cache()
        lm(x,cache=cache,**{k:v for k,v in emb.to_dict().items() if v is not None},
           skip_logits=True,logits_to_keep=1)
        mx.eval([c.state for c in cache])
        return cache

    def measure(cache,first,snapshots=None):
        nonlocal hits,pos
        hits=0
        for pos in range(first,17):
            result=lm(mx.array([[PREFIX[pos-1]]]),cache=cache,
                      skip_logits=pos!=16,logits_to_keep=1)
            if pos<16:
                mx.eval([c.state for c in cache])
                if snapshots is not None and pos in (9,15):
                    snapshots[pos+1]=deepcopy((cache,lm._position_ids,lm._rope_deltas))
        assert hits==int(kind!='base')
        logits=result.logits[0,-1]
        best=int(mx.argmax(logits).item())
        z={d:float(logits[t].item()) for d,t in TOKENS.items()}
        return dict(logits=z,top_id=best,top=local.tok.decode([best]),
                    top_logit=float(logits[best].item()),hits=hits,action=choose(z),
                    margin=z[g]-z[OPP[g]])

    def emit(result):
        row=rows[i,g]
        layer,where=SITES[kind]
        item=dict(id=i,goal=g,opp=OPP[g],kind=kind,layer=layer,
                  output_index_1based=where,prompt_length=len(row['input_ids']),
                  input_ids_sha256=prompt_hash(row['input_ids']),
                  **details,**result)
        print(json.dumps(item,ensure_ascii=False,allow_nan=False,separators=(',',':')),file=f)

    cls.__call__=hook
    try:
        with (out/'transfer.jsonl').open('x') as f:
            # One-map lookahead enables cyclic i+1 same-goal donors without
            # retaining 192 full per-token snapshots or recomputing baselines.
            snapshots={}
            for j in range(len(ids)+1):
                if j<len(ids):
                    i=ids[j]
                    kind='base'
                    for g in GOALS:
                        snap=snapshots[i,g]={}
                        row=rows[i,g]
                        result=measure(prefill(row),1,snap)
                        details=dict(captures={key(i,g,s):vector_hash(vectors[key(i,g,s)]) for s in POINTS})
                        emit(result)
                        assert all(row[t]==result[t] for t in ('logits','action','top','top_id')),(
                            i,g,'baseline mismatch',row['logits'],result['logits'])
                if not j:
                    continue
                i=ids[j-1]
                for g in GOALS:
                    snap=snapshots.pop((i,g))
                    for kind,site in SITES.items():
                        if kind=='base':
                            continue
                        recv=key(i,g,site)
                        donor=key(*source(i,g,kind,ids),site)
                        data=vectors[donor]
                        details=dict(receiver_key=recv)
                        if kind.startswith('random'):
                            target=distance(vectors[recv],data)
                            seed,data=noise(i,g,int(kind[-1]),vectors[recv],target)
                            details.update(seed=seed,norm_reference_key=donor,target_norm=target)
                        else:
                            details['donor_key']=donor
                        replacement=mx.array(data,dtype=mx.uint16).view(mx.bfloat16).reshape(1,1,2560)
                        loc=site[1]
                        cache,lm._position_ids,lm._rope_deltas=deepcopy(snap[loc])
                        result=measure(cache,loc)
                        emit(result)
                f.flush()
                if j==1 or j%4==0 or j==len(ids):
                    print('Completed maps',j,'of',len(ids),'elapsed s',round(time.monotonic()-start,2),flush=True)
    finally:
        cls.__call__=original
    assert not snapshots
    with (out/'vectors.npz').open('xb') as f:
        np.savez(f,**vectors)

if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=1:
        sys.exit('Run without arguments and without -O.')
    run(load_neutral())
    summary=verify()
    with (OUT/'transfer_summary.json').open('x') as fp:
        print(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False),file=fp)
