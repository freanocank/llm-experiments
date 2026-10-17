"""Decode the fixed deployment53 positive-only SFT endpoint after verified training."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='1')
from pathlib import Path
import argparse
import gc
import math
import shutil
import time
import traceback
from importlib import metadata
from deployment_sft_support_20261008 import *

def decode(arm,step,split):
    check_frozen();cfg=read(PROTOCOL);run=ROOT/cfg['generation_run']
    for d in ['inputs','outputs','logs']:(run/d).mkdir(parents=True,exist_ok=True)
    recon=ROOT/cfg['arms'][arm]['run'];assert read(recon/'run-manifest.json')['status']=='complete'
    verify(read(recon/'run-manifest.json')['files']);assert read(recon/'outputs/technical-probe-audit.json')['status']=='PASS'
    for cp in read(recon/'outputs/result.json')['checkpoints']:verify(cp['files'])
    if split=='regression300':
        decision=read(REPORT/'dev-selection.json');assert decision['status']=='FROZEN_BEFORE_NEW_REGRESSION_OUTPUTS'
        verify(read(REPORT/'dev200.analysis-manifest.json')['files'])
    import mlx.core as mx
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    from transformers import AutoTokenizer
    from sft_support import serialize_data
    from generate_deployment_errors_20261008 import generate_preserving_failure
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    tok=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
    if split=='dev200':
        valid=serialize_data(ROOT/cfg['arms'][arm]['package'],tok,'valid')
        prompts=[{'segment_id':r['segment_id'],'group_id':r['group_id'],'tokens':r['tokens'][:r['prefix']]} for r in valid]
    else:prompts=read_jsonl(ROOT/cfg['regression_prompts'])
    source=read(OLD_REPORT/f'{split}.comparison.json')
    assert [(x['segment_id'],x['group_id']) for x in prompts]==[(x['segment_id'],x['group_id']) for x in source]
    checkpoint=endpoint_path(arm,step)
    model=apply_lora_layers(load_model(Path(cfg['base_model']),lazy=False,strict=True,trust_remote_code=False),str(checkpoint));model.eval()
    output=generation_path(arm,step,split);assert not output.exists()
    save(run/f'inputs/{split}__{arm}_{step:03}.json',{'protocol':item(PROTOCOL),'adapter':item(checkpoint/'adapters.safetensors'),
         'source_rows':item(OLD_REPORT/f'{split}.comparison.json'),'prompts_sha256':__import__('hashlib').sha256(__import__('json').dumps(prompts,sort_keys=True).encode()).hexdigest(),'count':len(prompts)},exclusive=True)
    for i,row in enumerate(prompts,1):
        result=generate_preserving_failure(mx,model,tok,row['tokens'])
        append(output,{'arm':arm,'step':step,'index':i,'segment_id':row['segment_id'],'group_id':row['group_id'],**result})
        if result['failure_traceback']:
            raise RuntimeError('Full partial tokens and exception retained; stop without omitted outputs.')
        if i%50==0:event(run,'generation',arm=arm,step=step,split=split,done=i,total=len(prompts))
    check_frozen()
    save(output.with_suffix('.complete.json'),{'status':'PASS','rows':len(prompts),'files':[item(output),item(run/f'inputs/{split}__{arm}_{step:03}.json')],'completed_utc':utc()},exclusive=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--arm',choices=['sft'],required=True);p.add_argument('--split',choices=['dev200','regression300'],required=True);a=p.parse_args()
    decode(a.arm,read(PROTOCOL)['steps'],a.split)
