#!/usr/bin/env python3
"""Evaluate an adapter with the original mixed-precision deployment runtime."""
import os
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
if os.environ.get('MLX_ENABLE_TF32') != '1':
    raise RuntimeError('Native evaluation requires the historical MLX_ENABLE_TF32=1 setting')

import argparse
from collections import Counter
import gc
import json
from pathlib import Path
import mlx.core as mx
from mlx.utils import tree_flatten
from mlx_vlm.utils import load_model
from mlx_vlm.trainer.utils import apply_lora_layers
from transformers import AutoTokenizer

from run_ek2_sft import loss_fn, greedy_probe
from run_valid_comparison import generate
from sft_support import sha, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    request = json.loads(args.request.read_text())
    model_path, adapter = Path(request['model_dir']), Path(request['adapter'])
    if sha(adapter/'adapters.safetensors') != request['adapter_sha256']:
        raise ValueError('Adapter changed before native evaluation')
    if sha(model_path/'model.safetensors') != request['base_sha256']:
        raise ValueError('Base changed before native evaluation')
    mx.set_memory_limit(16*1024**3); mx.set_cache_limit(1024**3); mx.random.seed(42)
    tokenizer = AutoTokenizer.from_pretrained(str(model_path), local_files_only=True, trust_remote_code=False)
    model = apply_lora_layers(load_model(model_path, lazy=False, strict=True, trust_remote_code=False), str(adapter))
    model.eval()
    dtypes = dict(Counter(str(v.dtype) for _, v in tree_flatten(model.parameters())))
    outputs = []
    for index, row in enumerate(request.get('rows', []), 1):
        outputs.append({'segment_id': row['segment_id'], 'group_id': row['group_id'],
                        **generate(model, tokenizer, row['prompt_tokens'], 512)})
        if index % 50 == 0:
            print(json.dumps({'phase': 'native_validation', 'done': index}), flush=True)
    probe = request.get('probe')
    probe_result = None
    if probe:
        probe_loss = float(loss_fn(model, mx.array([probe['tokens']], dtype=mx.int32), probe['prefix']).item())
        probe_tokens = greedy_probe(model, tokenizer, probe)
        del model
        gc.collect(); mx.clear_cache()
        model = apply_lora_layers(load_model(model_path, lazy=False, strict=True, trust_remote_code=False), str(adapter))
        model.eval()
        second_loss = float(loss_fn(model, mx.array([probe['tokens']], dtype=mx.int32), probe['prefix']).item())
        second_tokens = greedy_probe(model, tokenizer, probe)
        if second_loss != probe_loss or second_tokens['token_ids'] != probe_tokens['token_ids']:
            raise ValueError('Native independent reload differs')
        probe_result = {'loss': probe_loss, 'reload_loss_difference': second_loss-probe_loss,
                        'reload_greedy_tokens_equal': True, 'generation': probe_tokens}
    write_json(args.output, {'rows': outputs, 'records': len(outputs), 'probe': probe_result,
        'MLX_ENABLE_TF32': '1', 'floating_dtype': 'original BF16/FP32', 'parameter_dtypes': dtypes,
        'adapter_sha256': request['adapter_sha256'], 'peak_metal_gb': mx.get_peak_memory()/1e9,
        'base_hash_unchanged': sha(model_path/'model.safetensors') == request['base_sha256']})


if __name__ == '__main__':
    main()
