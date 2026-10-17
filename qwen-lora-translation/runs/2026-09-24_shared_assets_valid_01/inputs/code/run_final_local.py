#!/usr/bin/env python3
"""Generate both final prompt conditions for one frozen local system."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path

os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
if os.environ.get('MLX_ENABLE_TF32') != '1':
    raise RuntimeError('Final local evaluation requires native MLX_ENABLE_TF32=1')

import mlx.core as mx
from mlx.utils import tree_flatten
from mlx_vlm.trainer.utils import apply_lora_layers
from mlx_vlm.utils import load_model
from transformers import AutoTokenizer

from final_eval_support import (ROOT, check_result_ids, event, file_item, frozen,
    read_jsonl, sha, verify_file_list, write_json)
from run_valid_comparison import generate


def run_local(run, arm):
    frozen(run)
    selection = json.loads((run/'inputs/selected_systems.json').read_text())
    prompts = read_jsonl(run/'inputs/prompts.local.jsonl')
    model_dir = Path(selection['model_dir'])
    verify_file_list(model_dir, selection['model_files'])
    system = selection['systems'][arm]
    if system['adapter']:
        verify_file_list(ROOT, system['files'])
    mx.set_memory_limit(16*1024**3)
    mx.set_cache_limit(1024**3)
    mx.random.seed(42)
    tokenizer = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True, trust_remote_code=False)
    model = load_model(model_dir, lazy=False, strict=True, trust_remote_code=False)
    if system['adapter']:
        model = apply_lora_layers(model, system['adapter'])
    model.eval()
    dtypes = dict(Counter(str(v.dtype) for _, v in tree_flatten(model.parameters())))
    paths = {c: run/f'outputs/{arm}{c}.local.jsonl' for c in (0, 1)}
    streams = {}
    try:
        streams = {c: p.open('x') for c, p in paths.items()}
        for index, prompt in enumerate(prompts, 1):
            condition = prompt['condition']
            output = {k: prompt[k] for k in ('segment_id', 'group_id', 'split', 'index')}
            output.update(cell=arm+str(condition), status='ok', prompt_tokens=len(prompt['tokens']))
            output.update(generate(model, tokenizer, prompt['tokens'], 512))
            streams[condition].write(json.dumps(output, ensure_ascii=False, allow_nan=False)+'\n')
            streams[condition].flush()
            if index == 1 or index % 50 == 0:
                event(run, 'local_generation', arm=arm, done=index, total=len(prompts),
                      peak_metal_gb=mx.get_peak_memory()/1e9)
    finally:
        for stream in streams.values():
            stream.close()
    counts = {}
    for condition, path in paths.items():
        rows = read_jsonl(path)
        check_result_ids(rows, prompts, arm+str(condition))
        counts[arm+str(condition)] = {'rows': len(rows),
            'empty': sum(not r['raw_text'].strip() for r in rows),
            'caps': sum(r['stop_reason'] == 'max_tokens' for r in rows),
            'output_tokens': sum(r['output_tokens'] for r in rows),
            'generation_seconds': sum(r['seconds'] for r in rows)}
    verify_file_list(model_dir, selection['model_files'])
    if system['adapter']:
        verify_file_list(ROOT, system['files'])
    write_json(run/f'outputs/{arm}.completion.json', {'status': 'COMPLETE', 'counts': counts,
        'parameter_dtypes': dtypes, 'MLX_ENABLE_TF32': '1', 'peak_metal_gb': mx.get_peak_memory()/1e9,
        'outputs': [file_item(p, run) for p in paths.values()], 'base_and_adapter_unchanged': True})
    event(run, 'local_system_complete', arm=arm, counts=counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--arm', choices=list('ABCDF'), required=True)
    args = parser.parse_args()
    run_local(args.run_dir.resolve(), args.arm)
