"""Fixed existing eight-pair likelihood localization, never a training job."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', MLX_ENABLE_TF32='1', TOKENIZERS_PARALLELISM='false')
import argparse
import fcntl
import gc
import hashlib
import json
import math
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'reports/error-span-diagnostic-20261009'

def utc():
    return datetime.now(timezone.utc).isoformat()

def read(p):
    return json.loads(Path(p).read_text())

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def item(p):
    return {'path': str(Path(p).resolve()), 'sha256': sha(p)}

def save(p, x, *, exclusive=False):
    with Path(p).open('x' if exclusive else 'w') as f:
        f.write(json.dumps(x, ensure_ascii=False, indent=2)+'\n')

def verify(plan):
    for f in plan['inputs']:
        assert sha(f['path']) == f['sha256'], f'SOURCE_DRIFT: {f["path"]}'

def prepare(plan):
    verify(plan)
    assert not (OUT/'token-mapping.json').exists()
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(plan['base'], local_files_only=True, trust_remote_code=False)
    pairs = {p['segment_id']: p for p in read(plan['pairs'])}
    rows = []
    for spec in plan['rows']:
        p = pairs[spec['segment_id']]
        for arm, field in [('chosen', 'project_target'), ('rejected', 'rejected_candidate')]:
            ids, prefix = p[arm+'_tokens'], p['prefix']
            text = tok.decode(ids, skip_special_tokens=False)
            prefix_text = tok.decode(ids[:prefix], skip_special_tokens=False)
            assert text.startswith(prefix_text)
            assert text[len(prefix_text):].startswith(p[field]), (p['segment_id'], arm)
            encoded = tok(text, add_special_tokens=False, return_offsets_mapping=True)
            assert encoded['input_ids'] == ids, (p['segment_id'], arm, 'full token roundtrip')
            phrase = spec[arm+'_span']
            start = len(prefix_text)+p[field].index(phrase)
            end = start+len(phrase)
            offsets = encoded['offset_mapping'][prefix:]
            mask = [i for i, (a,b) in enumerate(offsets) if a < end and b > start]
            assert mask and len(ids)-prefix == p[arm+'_target_tokens']
            assert all(a >= len(prefix_text) for a,b in offsets)
            coverage = set(c for i in mask for c in range(max(start, offsets[i][0]), min(end, offsets[i][1])))
            assert coverage == set(range(start, end)), (p['segment_id'], arm, 'span coverage')
            rows.append({'segment_id': p['segment_id'], 'arm': arm, 'label': spec['label'],
                         'tokens': ids, 'prefix': prefix, 'completion_token_ids': ids[prefix:],
                         'completion_text': text[len(prefix_text):], 'full_text': text,
                         'span_text': phrase, 'span_char_start': start, 'span_char_end': end,
                         'span_token_indices': mask, 'completion_offsets': offsets,
                         'overlapping_token_text': tok.decode([ids[prefix+i] for i in mask], skip_special_tokens=False),
                         'rejected_span_role': spec['rejected_span_role'],
                         'target_token_count': p[arm+'_target_tokens']})
    assert len(rows) == 16
    verify(plan)
    save(OUT/'token-mapping.json', {'status': 'PASS', 'utc': utc(), 'rows': rows,
                                  'plan': item(OUT/'plan.json'), 'optimizer_updates': 0, 'GPU_runs': 0}, exclusive=True)
    save(OUT/'state.json', {'status': 'TOKEN_MAPPING_PASS_GPU_NOT_RUN', 'updated_utc': utc(),
                          'pid': None, 'completed_sequences': 0, 'plan': item(OUT/'plan.json')})
    print('ALL16_FULL_TOKEN_ROUNDTRIPS_AND_SPAN_BOUNDARIES_PASS', flush=True)

def run(plan):
    verify(plan)
    mapping = read(OUT/'token-mapping.json')
    assert mapping['status'] == 'PASS' and mapping['plan']['sha256'] == sha(OUT/'plan.json')
    archive = read(plan['workbook_prerequisite'])
    assert archive['status'] == 'PASS'
    assert not (OUT/'likelihoods.jsonl').exists(), 'Preserve existing attempt.'
    lock = (OUT/'run.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
    save(OUT/'execution-inputs.json', {'utc': utc(), 'files': [item(Path(__file__)), item(OUT/'plan.json'),
        item(OUT/'token-mapping.json'), item(plan['workbook_prerequisite'])]}, exclusive=True)
    save(OUT/'state.json', {'status': 'RUNNING', 'pid': os.getpid(), 'updated_utc': utc(), 'completed_sequences': 0})
    import mlx.core as mx
    import mlx.nn as nn
    from mlx.utils import tree_flatten
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    mx.set_memory_limit(16*1024**3)
    mx.set_cache_limit(1024**3)
    mx.random.seed(42)
    done = 0
    model_info = []
    start_clock = time.monotonic()
    for model_name, adapter in plan['models'].items():
        model = apply_lora_layers(load_model(Path(plan['base']), lazy=False, strict=True, trust_remote_code=False), str(ROOT/adapter))
        model.eval()
        dtype_counts = {}
        for _, v in tree_flatten(model.parameters()):
            key = str(v.dtype)
            dtype_counts[key] = dtype_counts.get(key, 0)+1
        model_info.append({'model': model_name, 'adapter': item(ROOT/adapter/'adapters.safetensors'), 'dtypes': dtype_counts})
        for row in mapping['rows']:
            inputs = mx.array([row['tokens']], dtype=mx.int32)
            logits = model.language_model(inputs[:,:-1]).logits[:, row['prefix']-1:, :].astype(mx.float32)
            labels = inputs[:, row['prefix']:]
            # Two reductions of the same full native forward, no prompt token loss.
            token_lp = -nn.losses.cross_entropy(logits, labels, reduction='none')
            gather_sum = mx.take_along_axis(nn.log_softmax(logits, axis=-1), labels[...,None], axis=-1).sum()
            mx.eval(token_lp, gather_sum)
            values = token_lp[0].tolist()
            assert len(values) == row['target_token_count'] and all(math.isfinite(v) for v in values)
            diff = abs(math.fsum(values)-float(gather_sum.item()))
            if diff > plan['acceptance']['cross_entropy_logsoftmax_sum_max_difference']:
                save(OUT/f'failure-{model_name}-{row["segment_id"]}-{row["arm"]}.json',
                     {'row': row, 'logp': values, 'direct_gather_sum': float(gather_sum.item()), 'difference': diff}, exclusive=True)
                raise ValueError('Logp reductions differ; no results discarded or tolerance changed.')
            indices = set(row['span_token_indices'])
            inside = [v for i,v in enumerate(values) if i in indices]
            outside = [v for i,v in enumerate(values) if i not in indices]
            result = {'model': model_name, 'segment_id': row['segment_id'], 'arm': row['arm'],
                      'label': row['label'], 'token_logps': values, 'full_sum_logp': math.fsum(values),
                      'gather_sum_logp': float(gather_sum.item()), 'formula_difference': diff,
                      'span_sum_logp': math.fsum(inside), 'span_mean_logp': math.fsum(inside)/len(inside),
                      'rest_sum_logp': math.fsum(outside), 'rest_mean_logp': math.fsum(outside)/len(outside),
                      'span_tokens': len(inside), 'rest_tokens': len(outside),
                      'complete_tokens': len(values), 'utc': utc()}
            with (OUT/'likelihoods.jsonl').open('a') as f:
                f.write(json.dumps(result, ensure_ascii=False)+'\n')
            done += 1
            state = {'status': 'RUNNING', 'pid': os.getpid(), 'updated_utc': utc(), 'completed_sequences': done,
                     'total_sequences': 48, 'current_model': model_name, 'peak_metal_gib': mx.get_peak_memory()/1024**3,
                     'optimizer_updates': 0, 'new_generation': 0}
            save(OUT/'state.json', state)
            print(json.dumps({k:state[k] for k in ['completed_sequences','current_model','peak_metal_gib']}), flush=True)
            del inputs, logits, labels, token_lp, gather_sum
            gc.collect(); mx.clear_cache()
        del model
        gc.collect(); mx.clear_cache()
    verify(plan)
    assert done == 48
    result = {'status': 'COMPUTE_COMPLETE_ANALYSIS_PENDING', 'utc': utc(), 'pid': None,
              'completed_sequences': done, 'models': model_info, 'seconds': time.monotonic()-start_clock,
              'peak_metal_gib': mx.get_peak_memory()/1024**3, 'optimizer_updates': 0, 'new_generation': 0,
              'API_calls': 0, 'COMET_calls': 0, 'files': [item(OUT/'likelihoods.jsonl'), item(OUT/'token-mapping.json'), item(OUT/'plan.json')]}
    save(OUT/'complete.json', result, exclusive=True)
    save(OUT/'state.json', result)
    print('COMPLETE48_FULL_NATIVE_SEQUENCES_ANALYSIS_PENDING', flush=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--prepare-tokens', action='store_true')
    args = parser.parse_args()
    try:
        plan = read(OUT/'plan.json')
        prepare(plan) if args.prepare_tokens else run(plan)
    except BaseException:
        failure = OUT/f'failure-{time.time_ns()}.txt'
        failure.write_text(traceback.format_exc())
        save(OUT/'state.json', {'status': 'FAILED_INPUTS_RETAINED', 'utc': utc(), 'pid': None, 'failure': str(failure)})
        raise
