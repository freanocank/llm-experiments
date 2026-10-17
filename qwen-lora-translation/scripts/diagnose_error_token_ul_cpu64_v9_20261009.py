"""Four fixed masks: same full-model gradients, CPU64 vocabulary loss only."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='0')
import gc
import traceback
import numpy as np
import mlx.core as mx
from mlx_vlm.utils import load_model
from mlx_vlm.trainer.utils import apply_lora_layers
from grpo_precision import promote_floating_parameters
from error_token_ul_support_v2_20261009 import *
from error_token_ul_objective_v9_20261009 import ErrorTokenULObjective
from run_ek2_sft import loss_fn

OUT=ROOT/'reports/error-token-ul-cpu64-v9-20261009'

def main():
    check_frozen();OUT.mkdir(exist_ok=False);cfg=read(PROTOCOL)
    masks={r['segment_id']:r['mask'] for r in read(cfg['focus_masks']['path'])['rows']}
    pairs=[p for p in read(PACKAGE/'preference-pairs.json') if masks[p['segment_id']]];assert len(pairs)==4
    save(OUT/'plan.json',dict(utc=utc(),status='REGISTERED_BEFORE_GPU',pairs=pairs,
        repair='Only selected full-vocabulary logsumexp and independent weighted CE on CPU64; model and DPO stay originalFP32. Same math, mask, alpha, gradient tolerances. Host NumPy float64 logit derivative plus explicit MLX VJP, independently weighted-CE logit derivative and nn.value_and_grad pullback; full forward point exact, coordinate finite differences. Adds one full forward/backward seed pass, with discarded gradients, per masked example; same-VJP raw logits must match exactly.',
        formal_updates=0,inputs=[item(Path(__file__)),item(ROOT/'scripts/error_token_ul_objective_v9_20261009.py'),item(PROTOCOL),item(PREREG),
        item(ROOT/'reports/error-token-ul-numerics-v3-20261009/summary.json'),item(ROOT/'reports/error-token-ul-centered-v4-20261009/summary.json')]),exclusive=True)
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    initial=ROOT/cfg['initializer'];model=apply_lora_layers(load_model(Path(cfg['base_model']),lazy=False,strict=True,trust_remote_code=False),str(initial))
    model.config.lora=read(initial/'adapter_config.json');promote_floating_parameters(model);model.train()
    objective=ErrorTokenULObjective(model,cfg,{},None,loss_fn,masks);files=[]
    for i,pair in enumerate(pairs,1):
        value,a,b,numeric=objective.independent_local(pair)
        p=OUT/f'ul-{i}-logits.npz';np.savez_compressed(p,**numeric)
        files.append(objective.compare(a,b,value,float(numeric['independent_ul'].mean()),[pair],OUT/f'gradient-{i}.json',save,item,
            label='CPU64 full-vocabulary normalization only; all496 model gradient identity fixed tolerances'))
        print({'item':i,'segment_id':pair['segment_id'],'status':'PASS','value':value},flush=True)
        del a,b,numeric;gc.collect();mx.clear_cache()
    check_frozen();save(OUT/'summary.json',dict(status='ALL4_NUMERICAL_PROBES_PASS_NOT_FORMAL_TRAINING',files=files,
        formal_updates=0,peak_gib=mx.get_peak_memory()/1024**3),exclusive=True)

if __name__=='__main__':
    try:main()
    except BaseException:
        if OUT.exists():(OUT/'failure.txt').write_text(traceback.format_exc())
        raise
