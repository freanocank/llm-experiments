"""Read-only gradient diagnosis of attempt01; no optimizer or checkpoint mutation."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',MLX_ENABLE_TF32='0')
import math
from semantic_dpo_support_20260928 import *
import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten
from mlx_vlm.utils import load_model
from mlx_vlm.trainer.utils import apply_lora_layers
from run_ek2_sft import loss_fn

check_frozen(); cfg=read(PROTOCOL); mx.set_memory_limit(16*1024**3); mx.set_cache_limit(1024**3)
model=apply_lora_layers(load_model(Path(cfg['base_model']),lazy=False,strict=True,trust_remote_code=False),str(ROOT/cfg['initializer']))
from grpo_precision import promote_floating_parameters
precision=promote_floating_parameters(model)
model.config.lora=read(ROOT/cfg['initializer']/'adapter_config.json'); model.train()
p=read(ROOT/cfg['arms']['sft']['package']/'preference-pairs.json')[0]
refs=read(ROOT/cfg['arms']['sft']['run']/'inputs/reference-logps.json')['rows'][0]
assert p['segment_id']==refs['segment_id']
c,r=mx.array([p['chosen_tokens']],dtype=mx.int32),mx.array([p['rejected_tokens']],dtype=mx.int32)
prefix=p['prefix']; beta=cfg['DPO_beta']
rc,rr=mx.array(refs['chosen_logp']),mx.array(refs['rejected_logp'])
def lp(m,t):
    logits=m.language_model(t[:,:-1]).logits[:,prefix-1:,:].astype(mx.float32)
    return -nn.losses.cross_entropy(logits,t[:,prefix:],reduction='none').sum()
def dpo(m):return mx.logaddexp(mx.array(0.,dtype=mx.float32),-beta*((lp(m,c)-lp(m,r))-(rc-rr)))
def linear(m):return beta/2*(-lp(m,c)+lp(m,r))
def separate(m):return -.5*(beta*lp(m,c)-beta*lp(m,r))
lc,lr=lp(model,c),lp(model,r);mx.eval(lc,lr)
refs=dict(refs,chosen_logp=float(lc.item()),rejected_logp=float(lr.item()))
rc,rr=mx.array(refs["chosen_logp"]),mx.array(refs["rejected_logp"])
v,g=nn.value_and_grad(model,dpo)(model); u,h=nn.value_and_grad(model,linear)(model); w,j=nn.value_and_grad(model,separate)(model)
mx.eval(v,g,u,h,w,j)
gf,hf,jf=[dict(tree_flatten(x)) for x in [g,h,j]]
norm=lambda d: math.sqrt(sum(float(mx.sum(x.astype(mx.float32)**2).item()) for x in d.values()))
diff={k:float(mx.max(mx.abs(gf[k].astype(mx.float32)-hf[k].astype(mx.float32))).item()) for k in gf}
diff2={k:float(mx.max(mx.abs(gf[k].astype(mx.float32)-jf[k].astype(mx.float32))).item()) for k in gf}
dnorm=norm({k:gf[k].astype(mx.float32)-hf[k].astype(mx.float32) for k in gf})
result={'status':'DIAGNOSIS_NO_UPDATES','precision':precision,'TF32':'0','reference_mode':'train differentiable','utc':utc(),'pair':p['segment_id'],'DPO_loss':v.item(),'linear_loss':u.item(),
    'chosen_logp':lc.item(),'rejected_logp':lr.item(),'ref_chosen':refs['chosen_logp'],'ref_rejected':refs['rejected_logp'],
    'current_margin':beta*((lc.item()-lr.item())-(refs['chosen_logp']-refs['rejected_logp'])),
    'gradient_dtypes':list({str(x.dtype) for x in gf.values()}),'gradient_norm':norm(gf),'linear_gradient_norm':norm(hf),
    'gradient_diff_L2':dnorm,'gradient_relative_L2':dnorm/norm(gf),'max_abs_difference':max(diff.values()),
    'alternative_parenthesization_max_difference':max(diff2.values()),'per_tensor_abs_differences':diff,
    'top_differences':sorted(diff.items(),key=lambda kv:kv[1],reverse=True)[:8],
    'base_dtype':str(model.language_model.model.embed_tokens.weight.dtype) if hasattr(model.language_model,'model') else 'unknown'}
save(QUEUE/'gradient-diagnosis-fp32-train-02.json',result,exclusive=True)
print({k:v for k,v in result.items() if k!='per_tensor_abs_differences'})
