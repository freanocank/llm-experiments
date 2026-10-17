"""Replay registered complete captured trajectories in one process per precision."""
import argparse
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import time
import traceback
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/generation-precision-path-20261009'
def read(p): return json.loads(Path(p).read_text())
def utc(): return datetime.now(timezone.utc).isoformat()
def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(8 * 1024**2), b''): h.update(b)
    return h.hexdigest()
def item(p): return {'path': str(Path(p).resolve()), 'sha256': sha(p)}
def save(p, value, exclusive=False):
    with Path(p).open('x' if exclusive else 'w') as f:
        json.dump(value, f, ensure_ascii=False, indent=2); f.write('\n')
def verify(items):
    for x in items: assert sha(x['path']) == x['sha256'], 'SOURCE_DRIFT: ' + x['path']

def main(condition_key):
    plan = read(OUT/'plan.json'); spec = next(x for x in plan['conditions'] if x['key'] == condition_key)
    os.environ.update(MLX_ENABLE_TF32=spec['MLX_ENABLE_TF32'], HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false')
    directory = OUT/condition_key
    directory.mkdir(exist_ok=False)
    freeze = read(OUT/'execution-freeze.json'); verify(freeze['files']); verify(plan['sources'])
    assert read(plan['workbook_before_GPU'])['status'] == 'PASS'
    assert read(OUT/'cpu-independent-audit.json')['status'] == 'PASS_CPU_ONLY_GPU_NOT_RUN'
    import numpy as np
    import mlx.core as mx
    import mlx.nn as nn
    from mlx.utils import tree_flatten
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    from grpo_precision import promote_floating_parameters
    mx.set_memory_limit(plan['memory_limit_GiB']*1024**3); mx.set_cache_limit(1024**3); mx.random.seed(42)
    start = time.monotonic()
    model = apply_lora_layers(load_model(Path(plan['base']), lazy=False, strict=True, trust_remote_code=False), plan['adapter']); model.eval()
    promotion = promote_floating_parameters(model) if spec['promote_fp32'] else None
    dtypes = {}
    for name, val in tree_flatten(model.parameters()): dtypes[str(val.dtype)] = dtypes.get(str(val.dtype), 0) + 1
    initial_adapter = [(n, hashlib.sha256(np.asarray(v).tobytes()).hexdigest()) for n,v in tree_flatten(model.trainable_parameters())]
    save(directory/'manifest.json', {'status':'RUNNING','pid':os.getpid(),'utc':utc(),'condition':spec,'actual_env':os.environ['MLX_ENABLE_TF32'],'dtypes':dtypes,'promotion':promotion,'execution_freeze':item(OUT/'execution-freeze.json'),'optimizer_updates':0}, True)
    inputs = read(OUT/'inputs.json')['rows']; results = []
    for row in inputs:
        sid = row['segment_id']; tokens = row['fixed_teacher_forced_tokens']; prompt = row['prompt']['tokens']
        cache = model.language_model.make_cache(); x = mx.array([prompt], dtype=mx.int32)
        vectors = []; records = []; begin = time.monotonic()
        for j, token in enumerate(tokens):
            output = model.language_model(x, cache=cache).logits
            argmax = int(mx.argmax(output[0,-1]).item())  # same evaluation order as original greedy generator
            logits = output[0,-1].astype(mx.float32)
            values = np.asarray(logits).copy()
            finite = bool(np.isfinite(values).all())
            if not finite or (condition_key == 'native_tf32_1' and argmax != token) or mx.get_peak_memory()/1024**3 > plan['observed_peak_stop_GiB']:
                failed = directory/f'failure-{sid}-{j:04d}'; failed.mkdir()
                np.save(failed/'next-logits.npy', values)
                save(failed/'full-input.json', {'row':row,'condition':spec,'position':j,'expected_token':token,'argmax':argmax,'completed_positions':records,'finite':finite,'peak_GiB':mx.get_peak_memory()/1024**3}, True)
                if vectors: np.savez_compressed(failed/'prior-logits.npz', logits=np.stack(vectors))
                raise RuntimeError('Replay/finite/resource gate failed; full input and available vectors retained: '+str(failed))
            lp = nn.log_softmax(logits, axis=-1)
            selected = float(lp[token].item()); predicted = float(lp[argmax].item())
            assert math.isfinite(selected) and math.isfinite(predicted)
            top2 = np.partition(values, len(values)-2)[-2:]
            records.append({'position':j,'captured_token_id':token,'argmax_token_id':argmax,'captured_token_rank':1+int(np.count_nonzero(values>values[token])),
                            'captured_token_logp':selected,'argmax_logp':predicted,'top2_logit_margin':float(top2.max()-top2.min()),'captured_argmax_matches':argmax==token})
            vectors.append(values); x = mx.array([[token]], dtype=mx.int32)
        matrix = np.stack(vectors); target = directory/(sid+'.npz'); np.savez_compressed(target, logits=matrix)
        rec = {'segment_id':sid,'condition':condition_key,'prompt_token_ids':prompt,'forced_token_ids':tokens,'positions':records,'vectors':item(target),
               'shape':list(matrix.shape),'dtype':str(matrix.dtype),'seconds':time.monotonic()-begin,'first_argmax_disagreement':next((r['position'] for r in records if not r['captured_argmax_matches']),None),
               'argmax_disagreements':sum(not r['captured_argmax_matches'] for r in records),'peak_metal_GiB':mx.get_peak_memory()/1024**3}
        save(directory/(sid+'.json'), rec, True); results.append(rec)
        save(directory/'progress.json', {'status':'RUNNING','utc':utc(),'pid':os.getpid(),'completed_sequences':len(results),'condition':condition_key,'peak_metal_GiB':mx.get_peak_memory()/1024**3})
        print(json.dumps({'condition':condition_key,'segment_id':sid,'completed_sequences':len(results),'argmax_disagreements':rec['argmax_disagreements'],'peak_metal_GiB':rec['peak_metal_GiB']}), flush=True)
        del cache,x,output,logits,lp,matrix,vectors,values; gc.collect(); mx.clear_cache()
    final_adapter = [(n, hashlib.sha256(np.asarray(v).tobytes()).hexdigest()) for n,v in tree_flatten(model.trainable_parameters())]
    assert initial_adapter == final_adapter, 'In-memory trainable parameter drift'
    verify(plan['sources']); verify(freeze['files'])
    assert len(results)==8 and sum(len(r['positions']) for r in results)==plan['fixed_tokens_with_EOS_per_condition']
    complete = {'status':'COMPLETE_INDEPENDENT_AUDIT_PENDING','utc':utc(),'pid':None,'condition':spec,'sequences':8,'vectors':874,'seconds':time.monotonic()-start,'peak_metal_GiB':mx.get_peak_memory()/1024**3,
                'dtypes':dtypes,'promotion':promotion,'parameter_digest_before':initial_adapter,'parameter_digest_after':final_adapter,'optimizer_updates':0,'new_translations':0,'API_calls':0,'COMET_calls':0,
                'results':[item(directory/(r['segment_id']+'.json')) for r in results], 'full_logit_files':[r['vectors'] for r in results]}
    save(directory/'complete.json',complete,True); save(directory/'manifest.json',complete)
    print(condition_key+' COMPLETE_AUDIT_PENDING', flush=True)

if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--condition',required=True);args=parser.parse_args()
    try: main(args.condition)
    except BaseException:
        directory=OUT/args.condition;directory.mkdir(exist_ok=True)
        failure=directory/f'failure-{time.time_ns()}.txt';failure.write_text(traceback.format_exc())
        save(directory/'manifest.json',{'status':'FAILED','pid':None,'utc':utc(),'failure':str(failure),'optimizer_updates':0})
        raise
