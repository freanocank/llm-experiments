"""Diagnose rollout/full-sequence likelihood differences without any updates."""
import os
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
import json
from pathlib import Path
import sys
import numpy as np
import mlx.core as mx
from transformers import AutoTokenizer
from mlx_vlm.utils import load_model
from mlx_vlm.trainer.utils import apply_lora_layers
from grpo_policy import token_logp
from run_ek2_sft import training_mode
from sft_support import Recorder,write_json
import shutil

root=Path(__file__).resolve().parents[1]
rec=Recorder(Path(sys.argv[1]))
rec.freeze_code_and_environment({'purpose':'likelihood path diagnosis','training_updates':0,'source_run':'2026-09-22_grpo_smoke_01'})
for name in ('check_grpo_probability_paths.py','grpo_policy.py'):
    shutil.copyfile(root/'scripts'/name,rec.root/'inputs'/name)
model_path=Path.home()/'Models/mlx/Qwen3.5-4B-MLX-4bit'
tokenizer=AutoTokenizer.from_pretrained(str(model_path),local_files_only=True)
mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3)
model=apply_lora_layers(load_model(model_path,lazy=False,strict=True,trust_remote_code=False),str(root/'adapters/2026-09-22_sft_01/step-1006'))
row=json.loads((root/'runs/2026-09-22_grpo_smoke_01/outputs/rollouts.local.jsonl').read_text().splitlines()[0])
results=[]
for i,c in enumerate(row['candidates']):
    tokens=row['prompt_tokens']+c['completion_ids'];prefix=len(row['prompt_tokens'])
    x=mx.array([tokens],dtype=mx.int32)
    model.eval();eval_lp=np.array(token_logp(model,x,prefix,.6))
    training_mode(model);train_lp=np.array(token_logp(model,x,prefix,.6))
    old=np.array(c['old_logp'])
    details=[]
    for pos in np.argsort(np.abs(train_lp-old))[-8:][::-1]:
        details.append({'completion_position':int(pos),'full_position':int(pos)+prefix,
            'token':tokenizer.decode([c['completion_ids'][pos]]),'old':float(old[pos]),
            'eval_full':float(eval_lp[pos]),'train_full':float(train_lp[pos])})
    result={'candidate':i,'length':len(old),'eval_sample_max':float(np.max(np.abs(eval_lp-old))),
        'train_eval_max':float(np.max(np.abs(train_lp-eval_lp))),'largest_differences':details}
    results.append(result);rec.event('diagnosis',**result)
write_json(rec.root/'outputs/diagnosis.local.json',results)
rec.finish('complete','DIAGNOSTIC_ONLY_NO_UPDATES')
