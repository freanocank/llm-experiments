"""Frozen greedy inference on all 100 challenge entries; separate processes per system."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false', MLX_ENABLE_TF32='1')
import argparse
import fcntl
import sys
import time
from importlib import metadata
from challenge100_support_20261012 import *

def main(key):
    check_frozen()
    p = read(CONFIG)
    system = next(s for s in p['systems_in_execution_order'] if s['key'] == key)
    prompts = rows(RUN / 'inputs/prompts.jsonl')
    destination = RUN / f'outputs/{key}.jsonl'
    lock = (RUN / f'logs/{key}.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    complete = RUN / f'outputs/{key}.complete.json'
    if complete.exists():
        verify(read(complete)['files']); event('already_complete', key=key); return
    done = rows(destination) if destination.exists() else []
    assert [(r['segment_id'], r['group_id']) for r in done] == [(r['segment_id'], r['group_id']) for r in prompts[:len(done)]]
    assert all(r['status'] == 'ok' for r in done)
    import mlx.core as mx
    from transformers import AutoTokenizer
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    from run_valid_comparison import generate
    mx.set_memory_limit(16 * 1024**3); mx.set_cache_limit(1024**3); mx.random.seed(42)
    tokenizer = AutoTokenizer.from_pretrained(str(MODEL), local_files_only=True, trust_remote_code=False)
    model = load_model(MODEL, lazy=False, strict=True, trust_remote_code=False)
    if system['adapter_directory']:
        model = apply_lora_layers(model, system['adapter_directory'])
    model.eval()
    valid = rows(PACKAGE / 'training/sft/valid.jsonl')
    historical = read(system['reproduction_report'])
    template = read(PACKAGE / 'prompt.json')
    checks = []
    for i in range(3):
        messages = valid[i]['messages'][:-1]
        tokens = tokenizer.apply_chat_template(messages, tokenize=True, return_dict=False, add_generation_prompt=True, **template['chat_template_kwargs'])
        output = generate(model, tokenizer, tokens, 512)
        checks.append({'segment_id': historical[i]['segment_id'], 'exact_text_equal': output['raw_text'].strip() == historical[i][system['column']],
                       'expected': historical[i][system['column']], 'output': output, 'prompt_tokens': tokens})
    gate = {'utc': utc(), 'key': key, 'pass': all(c['exact_text_equal'] for c in checks), 'checks': checks,
            'versions': {k: metadata.version(k) for k in ('mlx', 'mlx-vlm', 'transformers')},
            'python': sys.version, 'MLX_ENABLE_TF32': '1', 'precision': p['generation']['precision']}
    save(RUN / f'logs/{key}.reproduction.{os.getpid()}.json', gate, exclusive=True)
    assert gate['pass'], 'Exact historical generation gate failed; challenge inference not started'
    mx.random.seed(42)
    start = time.monotonic()
    save(QUEUE / 'state.json', {'status': 'GENERATING', 'key': key, 'pid': os.getpid(), 'utc': utc(), 'completed': len(done)})
    save(RUN / 'run-manifest.json', {'status': 'generating', 'key': key, 'pid': os.getpid(), 'utc': utc(), 'training_updates': 0, 'challenge_opened': True})
    event('local_started', key=key, resume_from=len(done), reproduction_pass=True)
    for index, prompt in enumerate(prompts[len(done):], len(done) + 1):
        output = generate(model, tokenizer, prompt['tokens'], 512)
        assert tokenizer.decode(output['generated_token_ids'], skip_special_tokens=False) == output['raw_text']
        assert output['output_tokens'] == len(output['generated_token_ids'])
        result = {'system': key, 'status': 'ok', 'index': index, 'segment_id': prompt['segment_id'], 'group_id': prompt['group_id'],
                  'prompt_sha256': hashlib.sha256(json.dumps(prompt['tokens']).encode()).hexdigest(), **output}
        append(destination, result)
        if index == 1 or index % 10 == 0:
            event('local_progress', key=key, completed=index, total=100, peak_metal_GiB=mx.get_peak_memory() / 1024**3)
    outputs = rows(destination)
    assert len(outputs) == 100
    assert [(r['segment_id'], r['group_id']) for r in outputs] == [(r['segment_id'], r['group_id']) for r in prompts]
    check_frozen()
    save(complete, {'status': 'PASS', 'utc': utc(), 'system': key, 'records': 100, 'training_updates': 0,
         'seconds_since_challenge_start': time.monotonic() - start,
         'caps': sum(r['stop_reason'] == 'max_tokens' for r in outputs), 'empty': sum(not r['raw_text'].strip() for r in outputs),
         'peak_metal_GiB': mx.get_peak_memory() / 1024**3, 'files': [item(destination)]}, exclusive=True)
    event('local_complete', key=key, records=100)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--system', required=True, choices=['seed44', 'sft', 'base']); args = parser.parse_args()
    try:
        main(args.system)
    except BaseException:
        failure('generation-' + args.system)
        raise
