"""Bounded equivalent-form numerical diagnostic; no optimizer or new translations."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='0')
import gc
import math
import traceback
import numpy as np
import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten
from mlx_vlm.utils import load_model
from mlx_vlm.trainer.utils import apply_lora_layers
from grpo_precision import promote_floating_parameters
from error_token_ul_support_v2_20261009 import *
from error_token_ul_objective_v2_20261009 import ErrorTokenULObjective
from run_ek2_sft import loss_fn

OUT=ROOT/'reports/error-token-ul-numerics-v3-20261009'

def main():
    check_frozen();OUT.mkdir(exist_ok=False)
    cfg=read(PROTOCOL);pairs=read(PACKAGE/'preference-pairs.json')
    pair=next(p for p in pairs if p['segment_id']=='EK2-03729e49d96060c364d8')
    masks={r['segment_id']:r['mask'] for r in read(cfg['focus_masks']['path'])['rows']}
    save(OUT/'plan.json',dict(utc=utc(),status='REGISTERED_BEFORE_GPU',full_pair=pair,
        variants=['lse_difference','softplus_odds','expm1_of_fused_CE'],formal_updates=0,
        purpose='Diagnose numerical derivative discrepancy of equivalent same UL; no scientific hyperparameter sweep',
        tolerances=dict(absolute_gradient=1e-5,relative_gradient=1e-5,loss=1e-4),
        files=[item(Path(__file__)),item(PROTOCOL),item(PREREG),item(QUEUE/'technical-failure-receipt.json')]),exclusive=True)
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    initial=ROOT/cfg['initializer']
    model=apply_lora_layers(load_model(Path(cfg['base_model']),lazy=False,strict=True,trust_remote_code=False),str(initial))
    model.config.lora=read(initial/'adapter_config.json');promote_floating_parameters(model);model.train()
    def sequence_logp(model,tokens,prefix):
        z=model.language_model(tokens[:,:-1]).logits[:,prefix-1:,:].astype(mx.float32)
        return -mx.sum(nn.losses.cross_entropy(z,tokens[:,prefix:],reduction='none'))
    ref={r['segment_id']:r for r in read(ROOT/cfg['reference_cache_source'])['rows']}
    o=ErrorTokenULObjective(model,cfg,ref,sequence_logp,loss_fn,masks)
    def loss(model,pair,kind):
        z,ids=o.selected_logits(model,pair)
        bad=mx.take_along_axis(z,ids[:,None],axis=-1).squeeze(-1)
        other=mx.where(mx.arange(z.shape[-1])[None,:]==ids[:,None],-mx.inf,z)
        other_lse=mx.logsumexp(other,axis=-1)
        ce=nn.losses.cross_entropy(z,ids,reduction='none')
        if kind=='lse_difference':value=mx.logsumexp(z,axis=-1)-other_lse
        elif kind=='softplus_odds':value=mx.logaddexp(mx.array(0.,mx.float32),bad-other_lse)
        elif kind=='expm1_of_fused_CE':value=-mx.log(-mx.expm1(-ce))
        else:raise ValueError(kind)
        return mx.mean(value),z,ids,ce,other_lse
    rows=[]
    for kind in read(OUT/'plan.json')['variants']:
        (v,z,ids,ce,other_lse),ga=nn.value_and_grad(model,loss)(model,pair,kind)
        mx.eval(v,z,ids,ce,other_lse,ga)
        coefficients={
            'odds_lse':-mx.exp(mx.take_along_axis(z,ids[:,None],axis=-1).squeeze(-1)-other_lse),
            'ce_expm1':-mx.exp(-ce)/(-mx.expm1(-ce))}
        mx.eval(coefficients);a=o.flat(ga)
        z64=np.asarray(z).astype(np.float64);target=np.asarray(ids);maximum=z64.max(axis=-1)
        lp=z64[np.arange(len(target)),target]-(maximum+np.log(np.exp(z64-maximum[:,None]).sum(axis=1)))
        expected_value=float(np.mean(-np.log(-np.expm1(lp))))
        np.savez_compressed(OUT/(kind+'-logits.npz'),logits=z64,targets=target,ce=np.asarray(ce))
        for coeff_name,coeff in coefficients.items():
            _,gb=nn.value_and_grad(model,o.weighted_ce)(model,pair,mx.stop_gradient(coeff));mx.eval(gb);b=o.flat(gb)
            diffs={k:float(mx.max(mx.abs(a[k]-b[k])).item()) for k in a}
            norm=sum(float(mx.sum(x*x).item()) for x in a.values())
            err=sum(float(mx.sum((a[k]-b[k])**2).item()) for k in a)
            relative=math.sqrt(err/norm);absolute=max(diffs.values());ld=abs(float(v.item())-expected_value)
            passed=absolute<=1e-5 and relative<=1e-5 and ld<=1e-4
            rec=dict(kind=kind,coefficient=coeff_name,loss=float(v.item()),independent_loss=expected_value,
                loss_difference=ld,gradient_absolute=absolute,gradient_relative=relative,status='PASS' if passed else 'FAIL',
                gradient_differences=diffs,formal_updates=0)
            save(OUT/f'{kind}__{coeff_name}.json',rec,exclusive=True);rows.append(rec)
            print({k:v for k,v in rec.items() if k!='gradient_differences'},flush=True)
            del b,gb;gc.collect();mx.clear_cache()
        mx.save_safetensors(str(OUT/(kind+'-gradient.safetensors')),a)
        del ga,a,z,ids,ce,other_lse,coefficients;gc.collect();mx.clear_cache()
    check_frozen();save(OUT/'summary.json',dict(status='COMPLETE_SAME_ONE_PAIR_NUMERIC_DIAGNOSTIC_NOT_TRAINED',rows=rows,
        formal_updates=0,peak_gib=mx.get_peak_memory()/1024**3),exclusive=True)

if __name__=='__main__':
    try:main()
    except BaseException:
        if OUT.exists():(OUT/'failure.txt').write_text(traceback.format_exc())
        raise
