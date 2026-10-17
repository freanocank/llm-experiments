"""Bounded normalization diagnostic after v3; identical raw input, zero updates."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='0')
import gc
import math
import traceback
import numpy as np
import mlx.core as mx
import mlx.nn as nn
from mlx_vlm.utils import load_model
from mlx_vlm.trainer.utils import apply_lora_layers
from grpo_precision import promote_floating_parameters
from error_token_ul_support_v2_20261009 import *
from error_token_ul_objective_v2_20261009 import ErrorTokenULObjective
from run_ek2_sft import loss_fn

OUT=ROOT/'reports/error-token-ul-centered-v4-20261009'

def main():
    check_frozen();OUT.mkdir(exist_ok=False);cfg=read(PROTOCOL)
    pair=next(p for p in read(PACKAGE/'preference-pairs.json') if p['segment_id']=='EK2-03729e49d96060c364d8')
    saved=ROOT/'reports/error-token-ul-numerics-v3-20261009'
    previous=read(saved/'summary.json');assert previous['formal_updates']==0
    save(OUT/'plan.json',dict(utc=utc(),full_pair=pair,variants=['float64_coeff_to_original_CE','centered_lse','centered_softplus','centered_ce_expm1'],
        purpose='Same mathematical objective; shift logits by detached row maximum, preserving probabilities. No tolerance relaxation.',
        source=[item(Path(__file__)),item(saved/'summary.json')],formal_updates=0),exclusive=True)
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    initial=ROOT/cfg['initializer'];model=apply_lora_layers(load_model(Path(cfg['base_model']),lazy=False,strict=True,trust_remote_code=False),str(initial))
    model.config.lora=read(initial/'adapter_config.json');promote_floating_parameters(model);model.train()
    masks={r['segment_id']:r['mask'] for r in read(cfg['focus_masks']['path'])['rows']}
    o=ErrorTokenULObjective(model,cfg,{},None,loss_fn,masks)
    stored=np.load(saved/'lse_difference-logits.npz');z64=stored['logits'];ids64=stored['targets']
    maximum=z64.max(axis=1);lp=z64[np.arange(len(ids64)),ids64]-maximum-np.log(np.exp(z64-maximum[:,None]).sum(axis=1))
    coefficient64=-np.exp(lp)/(-np.expm1(lp));coeff=mx.array(coefficient64.astype(np.float32));expected_value=float((-np.log(-np.expm1(lp))).mean())
    _,basegrad=nn.value_and_grad(model,o.weighted_ce)(model,pair,coeff);mx.eval(basegrad);baseline=o.flat(basegrad)
    def compare(a,b,label):
        diffs={k:float(mx.max(mx.abs(a[k]-b[k])).item()) for k in a}
        n=sum(float(mx.sum(v*v).item()) for v in a.values());e=sum(float(mx.sum((a[k]-b[k])**2).item()) for k in a)
        result=dict(label=label,absolute=max(diffs.values()),relative=math.sqrt(e/n),differences=diffs)
        result['status']='PASS' if result['absolute']<=1e-5 and result['relative']<=1e-5 else 'FAIL'
        return result
    results=[]
    for kind in ['lse_difference','softplus_odds','expm1_of_fused_CE']:
        a=mx.load(str(saved/(kind+'-gradient.safetensors')))
        rec=compare(a,baseline,kind+'_versus_float64_coefficient_CE');save(OUT/(kind+'-float64.json'),rec,exclusive=True);results.append(rec)
        print({k:v for k,v in rec.items() if k!='differences'},flush=True)
    def centered(model,pair,kind,coefficient=None):
        raw,ids=o.selected_logits(model,pair)
        z=raw-mx.stop_gradient(mx.max(raw,axis=-1,keepdims=True))
        excluded=mx.where(mx.arange(z.shape[-1])[None,:]==ids[:,None],-mx.inf,z)
        bad=mx.take_along_axis(z,ids[:,None],axis=-1).squeeze(-1)
        other_lse=mx.logsumexp(excluded,axis=-1)
        ce=nn.losses.cross_entropy(z,ids,reduction='none')
        if kind=='centered_lse':v=mx.logsumexp(z,axis=-1)-other_lse
        elif kind=='centered_softplus':v=mx.logaddexp(mx.array(0.,mx.float32),bad-other_lse)
        elif kind=='centered_ce_expm1':v=-mx.log(-mx.expm1(-ce))
        elif kind=='centered_weighted_ce':v=ce*mx.stop_gradient(coefficient)
        else:raise ValueError(kind)
        return mx.mean(v),raw,ce
    (_,raw,_),eg=nn.value_and_grad(model,centered)(model,pair,'centered_weighted_ce',coeff)
    mx.eval(raw,eg);assert np.array_equal(np.asarray(raw),z64.astype(np.float32));expected=o.flat(eg)
    for kind in ['centered_lse','centered_softplus','centered_ce_expm1']:
        (v,raw,ce),g=nn.value_and_grad(model,centered)(model,pair,kind)
        mx.eval(v,raw,ce,g);a=o.flat(g);assert np.array_equal(np.asarray(raw),z64.astype(np.float32))
        rec=compare(a,expected,kind+'_versus_centered_CE');rec.update(loss=float(v.item()),loss_difference=abs(float(v.item())-expected_value))
        rec['status']='PASS' if rec['status']=='PASS' and rec['loss_difference']<=1e-4 else 'FAIL'
        save(OUT/(kind+'.json'),rec,exclusive=True);results.append(rec)
        mx.save_safetensors(str(OUT/(kind+'-gradient.safetensors')),a)
        print({k:v for k,v in rec.items() if k!='differences'},flush=True)
        del a,g,raw,ce;gc.collect();mx.clear_cache()
    save(OUT/'summary.json',dict(status='COMPLETE_NUMERIC_DIAGNOSTIC_ONLY',rows=results,
        formal_updates=0,coefficient_float64=coefficient64.tolist(),peak_gib=mx.get_peak_memory()/1024**3),exclusive=True)

if __name__=='__main__':
    try:main()
    except BaseException:
        if OUT.exists():(OUT/'failure.txt').write_text(traceback.format_exc())
        raise
