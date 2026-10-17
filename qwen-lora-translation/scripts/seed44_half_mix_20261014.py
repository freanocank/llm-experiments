#!/usr/bin/env python3
"""One fixed half-parameter candidate; no optimizer, new targets or API calls."""
import argparse
import gc
import hashlib
import json
import os
import shutil

os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='1')
from replay_pilot_support_20260927 import ROOT, MLX, EVAL, read, read_jsonl, save, append, item, verify, sha, utc, Path

QUEUE=ROOT/'reports/seed44-half-mix-queue-20261014'
REPORT=ROOT/'reports/seed44-half-mix-20261014'
PROTOCOL=ROOT/'configs/seed44_half_mix_20261014.json'


def check_frozen():
    frozen=read(QUEUE/'freeze.json');verify(frozen['files']);return frozen


def generation_path(arm,step,split):
    cfg=read(PROTOCOL);assert arm=='dpo' and step==0 and split in ['dev200','regression300']
    return ROOT/cfg['generation_run']/'outputs'/f'{split}__fixed-half.jsonl'


def load_model(adapter):
    import mlx.core as mx
    from mlx_vlm.utils import load_model as load
    from mlx_vlm.trainer.utils import apply_lora_layers
    cfg=read(PROTOCOL);mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    m=apply_lora_layers(load(Path(cfg['base_model']),lazy=False,strict=True,trust_remote_code=False),str(adapter));m.eval();return m


def build():
    check_frozen();cfg=read(PROTOCOL)
    import mlx.core as mx
    import numpy as np
    from mlx.utils import tree_flatten
    from transformers import AutoTokenizer
    from generate_deployment_errors_20261008 import generate_preserving_failure
    parent=ROOT/cfg['initializer'];full=ROOT/cfg['full_dpo_adapter'];out=ROOT/cfg['derived_adapter'];assert not out.exists();out.mkdir(parents=True)
    a=mx.load(str(parent/'adapters.safetensors'));b=mx.load(str(full/'adapters.safetensors'));assert a.keys()==b.keys() and len(a)==496
    mixed={};checks=[]
    for k in sorted(a):
        aa=np.array(a[k]);bb=np.array(b[k]);assert aa.dtype==bb.dtype==np.float32 and aa.shape==bb.shape
        value=(a[k]*.5+b[k]*.5).astype(mx.float32);mx.eval(value);vv=np.array(value)
        expected=(aa.astype(np.float64)*.5+bb.astype(np.float64)*.5).astype(np.float32)
        assert np.isfinite(vv).all() and np.array_equal(vv,expected)
        mixed[k]=value;checks.append({'name':k,'shape':list(vv.shape),'elements':vv.size,'numpy64_then_FP32_exact':True,
            'mixed_array_sha256':hashlib.sha256(vv.tobytes()).hexdigest()})
    mx.save_safetensors(str(out/'adapters.safetensors'),mixed);shutil.copy2(parent/'adapter_config.json',out/'adapter_config.json')
    again=mx.load(str(out/'adapters.safetensors'));assert again.keys()==mixed.keys()
    assert all(bool(mx.array_equal(again[k],v).item()) for k,v in mixed.items())
    tok=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
    source_prompts=read(ROOT/'runs/2026-10-14_seed44_semantic_generation_01/inputs/dev200.prompts.json')[:3]
    m=load_model(out);live=dict(tree_flatten(m.trainable_parameters()));assert live.keys()==mixed.keys()
    assert all(bool(mx.array_equal(live[k],v).item()) for k,v in mixed.items())
    first=[generate_preserving_failure(mx,m,tok,r['tokens']) for r in source_prompts]
    assert all(r['stop_reason']=='eos' and r['failure_traceback'] is None for r in first)
    del m,live;gc.collect();mx.clear_cache();m=load_model(out)
    second=[generate_preserving_failure(mx,m,tok,r['tokens']) for r in source_prompts]
    assert [r['generated_token_ids'] for r in first]==[r['generated_token_ids'] for r in second]
    save(QUEUE/'build-audit.json',{'status':'PASS','utc':utc(),'tensors':496,'coefficient':.5,'all_Numpy64_FP32_exact':True,
        'all_saved_loaded_model_parameters_exact':True,'fresh_reload_greedy3_exact':True,'three_probe_outputs':first,
        'new_optimizer_updates':0,'LoRA_factor_interpolation_not_exact_effective_weight_mean':True,
        'array_checks':checks,'model_files':[item(out/'adapters.safetensors'),item(out/'adapter_config.json')],
        'sources':[item(parent/'adapters.safetensors'),item(full/'adapters.safetensors')]},exclusive=True)
    check_frozen();print('ALL496_HALF_PARAMETERS_AND_GREEDY_RELOAD_PASS',flush=True)


def generate(split):
    check_frozen();cfg=read(PROTOCOL);audit=read(QUEUE/'build-audit.json');assert audit['status']=='PASS';verify(audit['model_files'])
    if split=='regression300':assert read(REPORT/'dev-selection.json')['status']=='FROZEN_BEFORE_REGRESSION_GENERATION'
    import mlx.core as mx
    from transformers import AutoTokenizer
    from generate_deployment_errors_20261008 import generate_preserving_failure
    tok=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
    original=ROOT/'runs/2026-10-14_seed44_semantic_generation_01/inputs'/f'{split}.prompts.json'
    prompts=read(original);rows=read(ROOT/'reports/seed44-semantic-20261014'/f'{split}.comparison.json')
    assert [(r['segment_id'],r['group_id']) for r in prompts]==[(r['segment_id'],r['group_id']) for r in rows]
    model=load_model(ROOT/cfg['derived_adapter']);path=generation_path('dpo',0,split);path.parent.mkdir(parents=True,exist_ok=True);assert not path.exists()
    for i,r in enumerate(prompts,1):
        out=generate_preserving_failure(mx,model,tok,r['tokens'])
        assert tok.decode(out['generated_token_ids'],skip_special_tokens=False)==out['raw_text']
        append(path,{'index':i,'segment_id':r['segment_id'],'group_id':r['group_id'],'coefficient':.5,'new_training_updates':0,**out})
        if out['failure_traceback']:raise RuntimeError('Full mixed-output failure retained')
        if i%50==0:print(json.dumps({'split':split,'done':i,'total':len(prompts)}),flush=True)
    save(path.with_suffix('.complete.json'),{'status':'PASS','rows':len(prompts),'files':[item(path),item(original),*audit['model_files']],'utc':utc()},exclusive=True)
    check_frozen()


def diagnose():
    check_frozen();cfg=read(PROTOCOL)
    import mlx.core as mx
    from transformers import AutoTokenizer
    from generate_deployment_errors_20261008 import generate_preserving_failure
    tok=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
    inputs=read(ROOT/'reports/seed44-semantic-20261014/training-side-diagnostic.inputs.json')
    model=load_model(ROOT/cfg['derived_adapter']);p=REPORT/'training-side.jsonl';assert not p.exists()
    for r in inputs:
        out=generate_preserving_failure(mx,model,tok,r['chosen_tokens'][:r['prefix']])
        append(p,{'segment_id':r['segment_id'],'source':r['source'],'reference':r['project_target'],**out})
        if out['failure_traceback']:raise RuntimeError('Diagnostic error retained')
    save(p.with_suffix('.complete.json'),{'status':'PASS','rows':12,'files':[item(p)],'scope':'Training-side diagnostic, not unseen accuracy'},exclusive=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('op',choices=['build','generate','diagnose']);p.add_argument('--split',choices=['dev200','regression300']);a=p.parse_args()
    if a.op=='generate':assert a.split;generate(a.split)
    else:{'build':build,'diagnose':diagnose}[a.op]()
