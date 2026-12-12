"""Exploratory, cross-fitted intervention at block 24, output token 16.

Use a held-out goal decoder for the projector only. The actual LM sees the
identical recipient input and original cache in all arms. The donor is the
opposite-goal placement and comes from the hash-verified transfer archive.
"""
from copy import deepcopy
import json
import time
import sys
from verify_subspace import (OUT,IDS,GOALS,OPP,SITE,key,vector_hash,prompt_hash,basis,
                             interventions,load_neutral,load_rows,verify,np)
from verify_transfer import POINTS
from policy import Local,DIR,choose,PREFIX

def run():
    import mlx.core as mx
    assert mx.metal.is_available() and mx.default_device().type==mx.gpu
    start=time.monotonic()
    table=load_neutral()
    old=load_rows(OUT/'transfer.jsonl',('id','goal','kind'))
    spaces,folds=basis()
    print('Preflight fold ranks',[f['rank'] for f in folds],
          'max held-out score error',max(f['max_abs_score_gap'] for f in folds),flush=True)
    with np.load(OUT/'vectors.npz',allow_pickle=False) as f:
        vectors={k:f[k] for k in f.files}
    local=Local()
    lm=local.model.language_model
    layers=lm.model.layers
    assert len(layers)==32
    depth={id(layer):j for j,layer in enumerate(layers,1)}
    cls=type(layers[0])
    assert all(type(layer) is cls for layer in layers)
    previous=cls.__call__
    pos=hits=0
    kind='base'
    replacement=None

    def raw(h):
        assert h.shape==(1,1,2560) and h.dtype==mx.bfloat16
        return np.asarray(h.view(mx.uint16),dtype='<u2').reshape(2560).copy()

    def hook(layer,*args,**kwargs):
        nonlocal hits
        h=previous(layer,*args,**kwargs)
        site=depth[id(layer)],pos
        if kind=='base' and site in POINTS:
            name=key(i,g,site)
            assert name not in captures
            captures[name]=vector_hash(raw(h))
            assert captures[name]==reference['captures'][name]
        elif kind!='base' and site==SITE:
            assert vector_hash(raw(h))==meta['before_hash']
            assert vector_hash(raw(replacement))==meta['after_hash']
            hits+=1
            return replacement
        return h

    def prepare():
        nonlocal pos
        pos=0
        lm._position_ids=None
        lm._rope_deltas=None
        x=mx.array([row['input_ids']])
        emb=local.model.get_input_embeddings(x)
        cache=lm.make_cache()
        lm(x,cache=cache,**{k:v for k,v in emb.to_dict().items() if v is not None},
           skip_logits=True,logits_to_keep=1)
        mx.eval([c.state for c in cache])
        for pos in range(1,16):
            lm(mx.array([[PREFIX[pos-1]]]),cache=cache,skip_logits=True,logits_to_keep=1)
            mx.eval([c.state for c in cache])
        return deepcopy((cache,lm._position_ids,lm._rope_deltas))

    cls.__call__=hook
    try:
        with (OUT/'subspace.jsonl').open('x') as out:
            for j,i in enumerate(IDS):
                for g in GOALS:
                    kind='base'
                    row=table[i,g]
                    reference=old[i,g,'base']
                    captures={}
                    snapshot=prepare()
                    for kind,bits,meta in interventions(i,g,spaces[j%6],vectors):
                        hits=0
                        pos=16
                        replacement=mx.array(bits,dtype=mx.uint16).view(mx.bfloat16).reshape(1,1,2560)
                        cache,lm._position_ids,lm._rope_deltas=deepcopy(snapshot)
                        result=lm(mx.array([[PREFIX[-1]]]),cache=cache,skip_logits=False,logits_to_keep=1)
                        assert hits==int(kind!='base')
                        z=result.logits[0,-1]
                        best=int(mx.argmax(z).item())
                        logits={d:float(z[t].item()) for d,t in DIR.items()}
                        item=dict(id=i,goal=g,opp=OPP[g],kind=kind,layer=SITE[0],output_index_1based=SITE[1],
                            input_ids_sha256=prompt_hash(row['input_ids']),hits=hits,
                            logits=logits,action=choose(logits),top_id=best,top=local.tok.decode([best]),
                            top_logit=float(z[best].item()),margin=logits[g]-logits[OPP[g]],
                            tied=list(logits.values()).count(max(logits.values()))>1,**meta)
                        if kind=='base':
                            item['captures']=captures
                            assert all(item[k]==reference[k] for k in ('captures','logits','action','top_id','top','top_logit')),(
                                i,g,'base mismatch',item['logits'],reference['logits'])
                        print(json.dumps(item,ensure_ascii=False,allow_nan=False,separators=(',',':')),file=out)
                out.flush()
                if j==0 or (j+1)%4==0:
                    print('Completed maps',j+1,'of',len(IDS),'elapsed s',round(time.monotonic()-start,2),flush=True)
    finally:
        cls.__call__=previous

if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=1:
        sys.exit('Run without options and with assertions enabled.')
    run()
    report=verify()
    with (OUT/'subspace_summary.json').open('x') as f:
        print(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False),file=f)
