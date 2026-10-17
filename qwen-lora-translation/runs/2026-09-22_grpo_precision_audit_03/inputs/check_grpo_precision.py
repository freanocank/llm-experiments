"""Compare FP32 rollout and teacher-forcing paths on a frozen failed sample."""
import os
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
import argparse
import gc
import json
from pathlib import Path
import shutil
import time
import traceback
import mlx.core as mx
import numpy as np
from mlx_vlm.utils import load_model
from mlx_vlm.trainer.utils import apply_lora_layers
from grpo_policy import token_logp
from grpo_precision import promote_floating_parameters
from run_ek2_sft import training_mode
from sft_support import Recorder, sha, write_json


def cached_logp(model, prefix, completions, temperature):
    model.eval()
    cache = model.language_model.make_cache()
    inputs = mx.array([prefix] * len(completions), dtype=mx.int32)
    scores = [[] for _ in completions]
    start = time.monotonic()
    for position in range(max(map(len, completions))):
        logits = model.language_model(inputs, cache=cache).logits[:, -1, :].astype(mx.float32) / temperature
        targets = [c[position] if position < len(c) else 248046 for c in completions]
        chosen = mx.array(targets, dtype=mx.int32)
        values = mx.take_along_axis(logits, chosen[:, None], axis=-1).squeeze(-1) - mx.logsumexp(logits, axis=-1)
        mx.eval(values)
        for j, value in enumerate(values.tolist()):
            if position < len(completions[j]):
                scores[j].append(value)
        inputs = chosen[:, None]
    del cache, inputs
    gc.collect(); mx.clear_cache()
    return [np.array(s, dtype=np.float64) for s in scores], time.monotonic() - start


def differences(left, right):
    delta = np.abs(left - right)
    return {'max_abs': float(delta.max()), 'mean_abs': float(delta.mean()),
            'tokens': len(delta), 'max_position': int(delta.argmax())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--source-line', type=int, default=1)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    rec = Recorder(args.run_dir)
    try:
        source = args.source.resolve() if args.source else root / 'runs/2026-09-22_grpo_smoke_01/outputs/rollouts.local.jsonl'
        model_path = Path.home() / 'Models/mlx/Qwen3.5-4B-MLX-4bit'
        source_data = json.loads(source.read_text().splitlines()[args.source_line-1])
        config = {'purpose': 'diagnose numerical precision; no gradients or parameter updates',
                  'source_sha256': sha(source), 'temperature': .6,
                  'floating_dtype': 'float32', 'group_size': 4,
                  'MLX_ENABLE_TF32': os.environ.get('MLX_ENABLE_TF32', '1 (library default)'),
                  'source_line': args.source_line, 'source_path': str(source),
                  'initialization': 'original SFT adapter; replay tokens, recompute both probability paths',
                  'gate': {'max_abs': .05, 'mean_abs': .005}}
        rec.freeze_code_and_environment(config)
        for name in ('check_grpo_precision.py', 'grpo_precision.py', 'grpo_policy.py'):
            shutil.copyfile(root / 'scripts' / name, rec.root / 'inputs' / name)
        rec.manifest['command'] = f'MLX_ENABLE_TF32={os.environ.get("MLX_ENABLE_TF32", "1")} {os.sys.executable} scripts/check_grpo_precision.py --run-dir {args.run_dir} --source {source} --source-line {args.source_line}'
        rec.manifest['model'].update(id='mlx-community/Qwen3.5-4B-MLX-4bit', dtype='4-bit packed weights, FP32 floating arithmetic', device='Apple Metal GPU')
        rec.save()
        mx.set_memory_limit(20 * 1024**3); mx.set_cache_limit(1024**3)
        base_hash = sha(model_path / 'model.safetensors')
        if base_hash != '5fb9acd0246866381cf8c5c354c6db1019f6498eec4ccb4f5edcc71ffeacb2db':
            raise ValueError('Base model hash changed')
        model = apply_lora_layers(load_model(model_path, lazy=False, strict=True, trust_remote_code=False),
                                 str(root / 'adapters/2026-09-22_sft_01/step-1006'))
        promotion = promote_floating_parameters(model)
        write_json(rec.root / 'outputs/precision_change.json', promotion)
        rec.event('precision_prepared', **promotion)
        prefix = source_data['prompt_tokens']
        completions = [c['completion_ids'] for c in source_data['candidates']]
        batch_lp, batch_seconds = cached_logp(model, prefix, completions, .6)
        rec.event('cached_batch_complete', seconds=batch_seconds, tokens=sum(map(len, completions)))
        results, raw = [], []
        for i, completion in enumerate(completions):
            tokens = mx.array([prefix + completion], dtype=mx.int32)
            model.eval(); eval_lp = np.array(token_logp(model, tokens, len(prefix), .6))
            training_mode(model); train_lp = np.array(token_logp(model, tokens, len(prefix), .6))
            single_lp, single_seconds = cached_logp(model, prefix, [completion], .6)
            row = {'candidate': i, 'length': len(completion),
                   'batch_cached_vs_train_full': differences(batch_lp[i], train_lp),
                   'single_cached_vs_train_full': differences(single_lp[0], train_lp),
                   'eval_full_vs_train_full': differences(eval_lp, train_lp),
                   'single_vs_batch_cached': differences(single_lp[0], batch_lp[i]),
                   'single_cached_seconds': single_seconds}
            results.append(row)
            raw.append({'candidate': i, 'completion_ids': completion, 'batch_cached': batch_lp[i].tolist(),
                        'single_cached': single_lp[0].tolist(), 'eval_full': eval_lp.tolist(), 'train_full': train_lp.tolist()})
            rec.event('candidate_checked', **row)
            write_json(rec.root / 'outputs/diagnosis.local.json', results)
        all_checks = [v for r in results for v in r.values() if isinstance(v, dict)]
        passed = all(v['max_abs'] <= .05 and v['mean_abs'] <= .005 for v in all_checks)
        result = {'status': 'PASS' if passed else 'FAIL', 'updates': 0, 'candidates': len(results),
                  'max_abs': max(v['max_abs'] for v in all_checks),
                  'max_mean_abs': max(v['mean_abs'] for v in all_checks),
                  'peak_metal_gb': mx.get_peak_memory()/1e9,
                  'base_file_unchanged': sha(model_path/'model.safetensors') == base_hash,
                  'formal_training_ready': False, 'next_gate': '10-source end-to-end smoke'}
        write_json(rec.root / 'outputs/probabilities.local.json', raw)
        write_json(rec.root / 'outputs/result.json', result)
        rec.event('complete', **result)
        rec.finish('complete', 'PRECISION_PARITY_PASS_DIAGNOSTIC_ONLY' if passed else 'PRECISION_PARITY_FAILED')
    except BaseException as error:
        (rec.root/'logs/failure.txt').write_text(traceback.format_exc())
        rec.event('failed', error=type(error).__name__, message=str(error))
        rec.finish('failed', 'NOT_PASSED')
        raise


if __name__ == '__main__':
    main()
