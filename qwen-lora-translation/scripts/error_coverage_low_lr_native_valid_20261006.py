"""Original deployment-precision validation in a separate serial process."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='1')
import argparse
import gc
from error_coverage_low_lr_support_20261006 import *

def main(request_path,output_path):
    check_frozen(); req=read(request_path); cfg=read(PROTOCOL)
    verify([req['adapter'],req['package_valid']])
    import mlx.core as mx
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    from transformers import AutoTokenizer
    from run_ek2_sft import evaluate
    from run_valid_comparison import generate
    from sft_support import serialize_data
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    tok=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
    valid=serialize_data(ROOT/cfg['arms'][req['arm']]['package'],tok,'valid');assert len(valid)==200
    def load():
        m=apply_lora_layers(load_model(Path(cfg['base_model']),lazy=False,strict=True,trust_remote_code=False),str(Path(req['adapter']['path']).parent));m.eval();return m
    model=load()
    native_match=None
    if req.get('verify_parent'):
        historical=read(ROOT/'reports/strong-sft-grpo-low-lr-20260924/comparison.local.json')
        for row,old in zip(valid[:3],historical[:3]):
            out=generate(model,tok,row['tokens'][:row['prefix']],512)
            assert row['segment_id']==old['segment_id'] and out['raw_text'].strip()==old['G']
        native_match=True
    loss,rows=evaluate(model,valid);difference=None
    if req.get('repeat'):
        del model;gc.collect();mx.clear_cache();model=load();second,again=evaluate(model,valid)
        assert loss==second and rows==again;difference=second-loss
    if req.get('verify_parent'):
        old=read(ROOT/cfg['arms'][req['arm']]['initial_loss_reference_run']/'outputs/valid_step_0000.json')
        assert loss==old['loss']
    save(output_path,{'step':req['step'],'loss':loss,'rows':rows,'native_parent_generation_exact':native_match,
         'MLX_ENABLE_TF32':'1','dtype':'original BF16/FP32','fresh_model_reload_loss_difference':difference,
         'adapter':req['adapter'],'request':item(request_path),'status':'PASS'},exclusive=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--request',required=True);p.add_argument('--output',required=True);a=p.parse_args();main(a.request,a.output)
