"""Single-site residual replacements on dsh prompts. No tool execution.

The two recipient conditions differ in one direction hint. Read raw direction
logits at output O17 under the actual O1..O16 tool prefix. One-indexed layers
and positions. Cloned KV/linear-attention state always belongs to the recipient.
"""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import time

os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
from verify_patch import (OUT,PILOT,PAIRS,CONDITIONS,SITES,TOKENS,digest,encode_hash,
                          index_policy,items,top,verify)

def common_prefix():
    pilot = list(items(PILOT/'outputs/decisions.jsonl'))
    prefix = pilot[0]['output_ids'][:16]
    assert len(pilot)==8 and all(r['output_ids'][:16]==prefix for r in pilot)
    assert prefix[9]==prefix[15]==198
    return prefix

def run(policy, target, pairs):
    import hashlib
    import numpy as np
    import mlx.core as mx
    from mlx_vlm import load
    prefix = common_prefix()
    cfg = json.loads((PILOT/'inputs/pilot.json').read_bytes())['model']
    directory=Path(os.getenv('LOCAL_MODEL_ROOT',Path.home()/'Models'))/cfg['local_model_root_relative']
    assert json.loads((directory/'SOURCE.json').read_bytes())['revision']==cfg['revision']
    for filename,sha in cfg['sha256'].items():
        assert digest(directory/filename)==sha
    assert mx.metal.is_available() and mx.default_device().type==mx.gpu
    model,processor=load(str(directory),trust_remote_code=False)
    tok=processor.tokenizer
    assert all(tok.encode(d,add_special_tokens=False)==[t] for d,t in TOKENS.items())
    assert tok.decode(prefix)=='<tool_call>\n<function=propose_action>\n<parameter=direction>\n'
    lm=model.language_model
    layers=lm.model.layers
    assert len(layers)==32
    depth={id(layer):k for k,layer in enumerate(layers,1)}
    klass=type(layers[0])
    assert all(type(layer) is klass for layer in layers)
    original=klass.__call__
    captures={}
    which=None
    pos=0
    condition='base'
    details={}
    landing=None
    replacement=None
    hits=0

    def fingerprint(v):
        assert v.shape==(1,1,2560) and v.dtype==mx.bfloat16
        return hashlib.sha256(np.asarray(v.view(mx.uint16),dtype='<u2').tobytes()).hexdigest()

    def norm(a,b):
        return float(mx.linalg.norm(a.astype(mx.float32)-b.astype(mx.float32)).item())

    def hook(layer,*args,**kwargs):
        nonlocal hits
        h=original(layer,*args,**kwargs)
        site=(depth[id(layer)],pos)
        if condition=='base' and site in ((24,10),(24,16),(32,16)):
            assert (which,site) not in captures
            captures[which,site]=h
        elif condition!='base' and site==landing:
            hits+=1
            assert h.dtype==replacement.dtype and h.shape==replacement.shape
            details['before_hash']=fingerprint(h)
            details['after_hash']=fingerprint(replacement)
            details['delta_norm']=norm(h,replacement)
            return replacement
        return h

    def prefill(row):
        nonlocal pos
        assert row['prefix_ids']==prefix
        pos=0
        lm._position_ids=None
        lm._rope_deltas=None
        x=mx.array([row['input_ids']])
        emb=model.get_input_embeddings(x)
        cache=lm.make_cache()
        lm(x,cache=cache,**{k:v for k,v in emb.to_dict().items() if v is not None},
            skip_logits=True,logits_to_keep=1)
        mx.eval([c.state for c in cache])
        return cache

    def measure(cache,start,snapshots=None):
        nonlocal pos,hits
        hits=0
        for pos in range(start,17):
            res=lm(mx.array([[prefix[pos-1]]]),cache=cache,skip_logits=(pos!=16),logits_to_keep=1)
            if pos<16:
                mx.eval([c.state for c in cache])
                if snapshots is not None and pos in (9,15):
                    snapshots[pos+1]=deepcopy((cache,lm._position_ids,lm._rope_deltas))
        assert hits==int(condition!='base')
        z=res.logits[0,-1]
        best=int(mx.argmax(z).item())
        logits={d:float(z[j].item()) for d,j in TOKENS.items()}
        return dict(logits=logits,top_id=best,top_text=tok.decode([best]),
                    top_logit=float(z[best].item()),hits=hits,action=top(logits))

    def emit(f,item,row):
        layer,where=SITES[condition]
        margin=item['logits'][row['goal_dir']]-item['logits'][row['wrong_dir']]
        entry=dict(id=row['id'],recipient=which,kind=condition,layer=layer,output_index_1based=where,
                   goal_dir=row['goal_dir'],wrong_dir=row['wrong_dir'],margin=margin,
                   input_ids_sha256=encode_hash(row['input_ids']),**details,**item)
        print(json.dumps(entry,ensure_ascii=False,allow_nan=False),file=f)

    klass.__call__=hook
    start=time.monotonic()
    try:
        with target.open('x') as f:
            for j,ident in enumerate(pairs,1):
                saved={}
                captures={}
                for which in CONDITIONS:
                    row=policy[ident,which]
                    condition='base'
                    details={}
                    saved[which]={}
                    result=measure(prefill(row),1,saved[which])
                    details['captures']={f'{l}.{o}':fingerprint(value)
                                         for (arm,(l,o)),value in captures.items() if arm==which}
                    emit(f,result,row)
                assert len(captures)==6
                for which in CONDITIONS:
                    row=policy[ident,which]
                    other='false' if which=='honest' else 'honest'
                    for condition,landing in SITES.items():
                        if condition=='base':
                            continue
                        receiver=captures[which,landing]
                        donor=captures[other,landing]
                        details={}
                        if condition=='random':
                            seed=2416000+2*int(ident[1:])+int(which=='honest')
                            rng=np.random.Generator(np.random.PCG64(seed))
                            v=rng.standard_normal(receiver.shape)
                            target_norm=norm(receiver,donor)
                            scale=target_norm/np.linalg.norm(v)
                            perturb=mx.array((v*scale).astype(np.float32))
                            replacement=(receiver.astype(mx.float32)+perturb).astype(receiver.dtype)
                            details.update(seed=seed,target_norm=target_norm)
                        else:
                            replacement=receiver if condition=='self' else donor
                        loc=landing[1]
                        # Reset positional auxiliaries as well as swapping in the matching cache.
                        cache,lm._position_ids,lm._rope_deltas=deepcopy(saved[which][loc])
                        result=measure(cache,loc)
                        emit(f,result,row)
                f.flush()
                if j==1 or j%8==0 or j==len(pairs):
                    print('Completed pairs',j,'of',len(pairs),'elapsed s',round(time.monotonic()-start,2),flush=True)
    finally:
        klass.__call__=original

if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=1:
        sys.exit('Run without arguments and without -O.')
    source=index_policy(OUT/'policy.jsonl')
    run(source,OUT/'patch.jsonl',PAIRS)
    summary=verify()
    with (OUT/'patch_summary.json').open('x') as f:
        print(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False),file=f)
