"""No-update diagnostic of full long-sequence DPO gradient paths."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false', MLX_ENABLE_TF32='0')
import gc
import math
from pathlib import Path
from coverage_dpo_support_20261003 import *


def main():
    check_frozen(); cfg = read(PROTOCOL)
    out = QUEUE / 'long-gradient-diagnostic-aux-v2'
    assert not out.exists(); out.mkdir()
    import mlx.core as mx
    import mlx.nn as nn
    from mlx.utils import tree_flatten, tree_unflatten
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    from grpo_precision import promote_floating_parameters
    mx.set_memory_limit(16*1024**3); mx.set_cache_limit(1024**3); mx.random.seed(42)
    initial = ROOT / cfg['initializer']
    model = apply_lora_layers(load_model(Path(cfg['base_model']), lazy=False, strict=True, trust_remote_code=False), str(initial))
    promote_floating_parameters(model); model.train()
    pairs = read(ROOT / cfg['arms']['sft']['package'] / 'preference-pairs.json')
    pair = max(pairs, key=lambda p:max(len(p['chosen_tokens']),len(p['rejected_tokens'])))
    refs = read(ROOT / cfg['arms']['sft']['run'] / 'inputs/reference-logps.json')
    ref = next(r for r in refs['rows'] if r['segment_id'] == pair['segment_id'])
    c, r = mx.array([pair['chosen_tokens']], mx.int32), mx.array([pair['rejected_tokens']], mx.int32)
    rc, rr = mx.array(ref['chosen_logp']), mx.array(ref['rejected_logp'])
    beta = cfg['DPO_beta']; prefix = pair['prefix']
    save(out / 'input.json', {'pair':pair, 'ref':ref, 'protocol':item(PROTOCOL), 'parent':item(initial/'adapters.safetensors'),
        'formal_updates':0, 'MLX_ENABLE_TF32':'0'}, exclusive=True)

    def lp(m, tokens):
        logits = m.language_model(tokens[:,:-1]).logits[:,prefix-1:,:].astype(mx.float32)
        return -mx.sum(nn.losses.cross_entropy(logits,tokens[:,prefix:],reduction='none'))

    def dpo_aux(m, ref_c, ref_r):
        cp,rp=lp(m,c),lp(m,r)
        margin=beta*((cp-rp)-(ref_c-ref_r))
        return mx.logaddexp(mx.array(0.,mx.float32),-margin),cp,rp

    (cache_loss,cache_c,cache_r),cache_grad=nn.value_and_grad(model,dpo_aux)(model,mx.array(0.,mx.float32),mx.array(0.,mx.float32))
    mx.eval(cache_loss,cache_c,cache_r,cache_grad)
    rc,rr=mx.array(cache_c.item()),mx.array(cache_r.item())
    ref={**ref,'chosen_logp':cache_c.item(),'rejected_logp':cache_r.item()}
    del cache_loss,cache_c,cache_r,cache_grad;gc.collect();mx.clear_cache()

    def dpo(m):
        return dpo_aux(m,rc,rr)[0]

    def linear(m):
        return beta/2 * (-lp(m,c)+lp(m,r))

    def differences(a,b):
        a,b = dict(tree_flatten(a)),dict(tree_flatten(b))
        per = {k:float(mx.max(mx.abs(a[k].astype(mx.float32)-b[k].astype(mx.float32))).item()) for k in a}
        squared = sum(float(mx.sum((a[k].astype(mx.float32)-b[k].astype(mx.float32))**2).item()) for k in a)
        scale = sum(float(mx.sum(b[k].astype(mx.float32)**2).item()) for k in b)
        return {'max_absolute':max(per.values()),'relative_L2':math.sqrt(squared/max(scale,1e-30)),
            'per_tensor':per, 'largest_tensor':max(per,key=per.get), 'tensor_count':len(per)}

    (dl,aux_c,aux_r),dg = nn.value_and_grad(model,dpo_aux)(model,rc,rr)
    ll,lg = nn.value_and_grad(model,linear)(model)
    mx.eval(dl,dg,ll,lg)
    mx.save_safetensors(str(out/'shared-DPO-gradient.safetensors'),dict(tree_flatten(dg)))
    mx.save_safetensors(str(out/'shared-linear-gradient.safetensors'),dict(tree_flatten(lg)))
    first = differences(dg,lg)
    cl,cg = nn.value_and_grad(model,lp)(model,c)
    rl,rg = nn.value_and_grad(model,lp)(model,r)
    mx.eval(cl,cg,rl,rg)
    cf,rf = dict(tree_flatten(cg)),dict(tree_flatten(rg))
    margin = float(beta*((cl.item()-rl.item())-(ref['chosen_logp']-ref['rejected_logp'])))
    factor = beta/(1+math.exp(margin))
    manual = tree_unflatten([(k, -factor*cf[k].astype(mx.float32)+factor*rf[k].astype(mx.float32)) for k in cf])
    half = tree_unflatten([(k, beta/2*(-cf[k].astype(mx.float32)+rf[k].astype(mx.float32))) for k in cf])
    mx.eval(manual,half)
    mx.save_safetensors(str(out/'separate-DPO-gradient.safetensors'),dict(tree_flatten(manual)))
    result = {'utc':utc(), 'segment_id':pair['segment_id'], 'chosen_sequence':len(pair['chosen_tokens']),
        'rejected_sequence':len(pair['rejected_tokens']), 'DPO_loss':dl.item(), 'expected_log2':math.log(2),'aux_chosen_logp':aux_c.item(),'aux_rejected_logp':aux_r.item(),
        'separate_chosen_logp':cl.item(),'cached_chosen_logp':ref['chosen_logp'],
        'separate_rejected_logp':rl.item(),'cached_rejected_logp':ref['rejected_logp'],
        'margin':margin,'chain_rule_factor':factor,'shared_DPO_vs_shared_linear':first,
        'separate_DPO_vs_separate_half':differences(manual,half),
        'shared_DPO_vs_separate_DPO':differences(dg,manual),
        'shared_linear_vs_separate_half':differences(lg,half),
        'formal_updates':0,'peak_metal_gb':mx.get_peak_memory()/1e9}
    save(out/'result.json',result,exclusive=True)
    print({k: ({n:v for n,v in value.items() if n!='per_tensor'} if isinstance(value,dict) else value) for k,value in result.items()},flush=True)
    del model;gc.collect();mx.clear_cache()


if __name__ == '__main__':
    main()
