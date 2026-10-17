#!/usr/bin/env python3
"""Full-input MetricX runtime, device-parity and training-side diagnostic checks."""
from datetime import datetime, timezone
import gc
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import time

os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
import torch
from transformers import AutoTokenizer
from sft_support import read_jsonl, sha, write_json


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    root = Path(__file__).resolve().parents[1]
    output = root/'reports/metricx-preflight-20260922'
    if (output/'runtime-started.json').exists():
        raise ValueError('Use another report version for a second runtime attempt')
    receipt = json.loads((root/'resources/metricx_weights_20260922.local.json').read_text())
    for item in receipt['files']:
        if sha(item['path']) != item['sha256']:
            raise ValueError('MetricX checkpoint resource changed')
    torch.set_num_threads(4)
    torch.manual_seed(42)
    tokenizer = AutoTokenizer.from_pretrained(str(Path.home()/'Models/metrics/mt5-xl-tokenizer'), local_files_only=True)
    comet_tokenizer = AutoTokenizer.from_pretrained(str(Path.home()/'Models/metrics/xlm-roberta-large-tokenizer'), local_files_only=True)

    def encode(row):
        text = f"source: {row['source']} candidate: {row['hypothesis']} reference: {row['reference']}"
        ids = tokenizer.encode(text, add_special_tokens=True, truncation=False)
        if len(ids) > 1536 or ids[-1] != tokenizer.eos_token_id:
            raise ValueError('Cannot score this complete formatted input')
        return torch.tensor([ids[:-1]], dtype=torch.long)

    training = read_jsonl(root/'data/prepared/ek2-real-v0.1/canonical/train_grpo.jsonl')
    selected = [r for r in training if 70 <= len(r['target']) <= 220 and '[' not in r['target'] and '\\n' not in r['target']][:8]
    if len(selected) != 8:
        raise ValueError('Diagnostic selection is incomplete')
    cases = []
    for i, row in enumerate(selected):
        base = {'segment_id': row['segment_id'], 'source': row['source'], 'reference': row['target']}
        variants = {'reference': row['target'], 'remove_half': row['target'][:len(row['target'])//2], 'repeat_three': row['target']*3, 'unrelated_reference': selected[(i+1)%len(selected)]['target']}
        for kind, hypothesis in variants.items():
            case = {**base, 'variant': kind, 'hypothesis': hypothesis}
            case['metricx_input_tokens'] = encode(case).shape[1]
            case['comet_hypothesis_tokens'] = len(comet_tokenizer.encode(hypothesis, truncation=False))
            cases.append(case)
    failed_source = next(r for r in training if r['segment_id']=='EK2-59d484e6964f3f8dec6f')
    for repeats in [1, 6]:
        case = {'segment_id': failed_source['segment_id'], 'source': failed_source['source'], 'reference': failed_source['target'], 'hypothesis': failed_source['target']*repeats, 'variant': f'capacity_reference_repeat_{repeats}'}
        case['metricx_input_tokens'] = encode(case).shape[1]
        case['comet_hypothesis_tokens'] = len(comet_tokenizer.encode(case['hypothesis'], truncation=False))
        cases.append(case)
    if cases[-1]['comet_hypothesis_tokens'] <= 510:
        raise ValueError('Capacity diagnostic does not exercise COMET overflow')
    write_json(output/'runtime-started.json', {'utc': datetime.now(timezone.utc).isoformat(), 'cases': len(cases), 'dtype': 'float32 from published bf16 checkpoint', 'purpose': 'Diagnostic only; no training or final-test data generation', 'device_parity_tolerance': .002, 'test_or_challenge_read': False})
    write_json(output/'diagnostic-cases.local.json', cases)
    shutil.copyfile(__file__, output/'check_metricx_runtime.py')
    model_path = Path.home()/'Models/metrics/metricx-24-large-bf16'

    def load(mod):
        model, info = mod.MT5ForRegression.from_pretrained(str(model_path), local_files_only=True, torch_dtype=torch.float32, output_loading_info=True)
        if any(info[k] for k in ['missing_keys','unexpected_keys','mismatched_keys','error_msgs']):
            raise ValueError('Model loading did not exactly match checkpoint: '+str(info))
        return model.eval()

    def score(model, row, device):
        ids = encode(row).to(device)
        mask = torch.ones_like(ids)
        start = time.monotonic()
        with torch.inference_mode():
            value = model(input_ids=ids, attention_mask=mask, use_cache=False).predictions
        scalar = float(value.detach().cpu().item())
        if not 0 <= scalar <= 25:
            raise ValueError('Nonfinite or invalid MetricX score')
        return {'score': scalar, 'seconds': time.monotonic()-start, 'input_tokens': ids.shape[1]}

    official = module(output/'metricx_models_official.py', 'metricx_official')
    patched = module(output/'metricx_models_device.py', 'metricx_device')
    original = load(official)
    parity_cases = [cases[0], cases[3], cases[-1]]
    reference_scores = [score(original, row, 'cpu') for row in parity_cases]
    del original
    gc.collect()
    model = load(patched)
    patched_scores = [score(model, row, 'cpu') for row in parity_cases]
    cpu_diff = max(abs(a['score']-b['score']) for a,b in zip(reference_scores, patched_scores))
    if cpu_diff > 1e-6:
        raise ValueError('Device-only patch changed CPU scores')
    model.to('mps')
    mps_scores = [score(model, row, 'mps') for row in parity_cases]
    device_diff = max(abs(a['score']-b['score']) for a,b in zip(reference_scores, mps_scores))
    if device_diff > .002:
        raise ValueError('CPU/MPS discrepancy exceeds declared tolerance')
    write_json(output/'device-parity.json', {'original_cpu': reference_scores, 'patched_cpu': patched_scores, 'patched_mps': mps_scores, 'cpu_patch_max_abs_difference': cpu_diff, 'mps_max_abs_difference': device_diff, 'tolerance': .002})
    results = []
    for row in cases:
        result = {**row, **score(model, row, 'mps')}
        results.append(result)
        with (output/'diagnostic-scores.local.jsonl').open('a') as stream:
            stream.write(json.dumps(result, ensure_ascii=False, allow_nan=False)+'\n')
        print(json.dumps({k: result[k] for k in ['segment_id','variant','score','seconds','input_tokens']}, ensure_ascii=False), flush=True)
    direction = {}
    for variant in ['remove_half','repeat_three','unrelated_reference']:
        pairs = [(results[4*i]['score'], results[4*i+['reference','remove_half','repeat_three','unrelated_reference'].index(variant)]['score']) for i in range(8)]
        direction[variant] = {'degradation_scores_higher': sum(b>a for a,b in pairs), 'pairs': len(pairs), 'mean_score_increase': sum(b-a for a,b in pairs)/len(pairs)}
    result = {'utc': datetime.now(timezone.utc).isoformat(), 'technical_status': 'PASS_FULL_INPUT_AND_DEVICE_PARITY', 'quality_diagnostics': direction, 'cases': len(results), 'dtype': 'float32; original checkpoint was bf16', 'cpu_patch_max_abs_difference': cpu_diff, 'mps_max_abs_difference': device_diff, 'long_candidate_test': {'complete_input_tokens': cases[-1]['metricx_input_tokens'], 'comet_candidate_tokens': cases[-1]['comet_hypothesis_tokens'], 'reference_score': results[-2]['score'], 'repeated_score': results[-1]['score']}, 'mps_allocated_gb': torch.mps.current_allocated_memory()/1e9, 'mps_driver_allocated_gb': torch.mps.driver_allocated_memory()/1e9, 'mean_mps_seconds_per_case': sum(r['seconds'] for r in results)/len(results), 'formal_reward_adopted': False, 'test_or_challenge_read': False, 'limitations': ['Eight deterministic training-side texts are a diagnostic, not independent validation of translation metric quality', 'References are historical project translations, not certified gold', 'Diagnostic perturbations are not added to any training or test dataset', 'The original lost overflow candidate is not reproduced', 'Concurrent GPU timing is not a standalone performance or energy benchmark']}
    write_json(output/'runtime-result.json', result)
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
