#!/usr/bin/env python3
"""Resume the interrupted original rank16 arm with adapter AND Adam state, auditing overlap."""
import argparse
import gc
import json
import math
import os
from pathlib import Path
import resource
import shutil
import time
import traceback

os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten, tree_unflatten
import numpy as np
from transformers import AutoTokenizer
from mlx_vlm.utils import load_model
from mlx_vlm.trainer.adapter_utils import linear_to_lora_layers
from mlx_vlm.trainer.lora_layers import LoRALinear
from mlx_vlm.trainer.utils import apply_lora_layers, save_adapter

from corpus_rules import syntax_flags
from run_ek2_sft import evaluate, greedy_probe, loss_fn
from run_valid_comparison import generate
from sft_support import Recorder, read_jsonl, serialize_data, sha, system_memory, write_json


def attach_adapter_depth32(model, rank):
    """Adapt all 32 repeated hybrid blocks, leaving the quantized base frozen."""
    model.freeze()
    settings = {'rank': rank, 'dropout': 0.0, 'scale': 20.0}
    linear_to_lora_layers(model, 32, settings)
    keys = [name for name, module in model.named_modules() if isinstance(module, LoRALinear)]
    layers = {int(name.split('.')[3]) for name in keys
              if name.startswith('language_model.model.layers.')}
    if not keys or len(layers) != 32 or layers != set(range(32)) or any(
            not name.startswith('language_model.model.layers.') for name in keys):
        raise ValueError('LoRA modules must cover exactly all 32 language blocks')
    params = tree_flatten(model.trainable_parameters())
    if any(not name.endswith(('.lora_a', '.lora_b')) for name, _ in params):
        raise ValueError('Unexpected trainable base parameter')
    model.config.lora = {'fine_tune_type': 'lora', 'num_layers': 32,
                         'lora_parameters': {**settings, 'keys': keys}}
    mx.eval(model.trainable_parameters())
    return {'modules': keys, 'parameter_tensors': len(params),
            'trainable_parameters': sum(value.size for _, value in params),
            'tensor_shapes': {key: list(value.shape) for key, value in params}}


def training_mode_depth32(model):
    # The frozen-prefix optimization in the 16-layer runner sets layers 0–15
    # to eval. Those layers are trainable in this arm. Qwen3.5's eval-mode
    # gated-delta Metal kernel has no VJP, so all adapted layers need the
    # differentiable training path. Base weights remain frozen by freeze().
    model.train()


def append(path, value):
    with path.open('a') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, allow_nan=False) + '\n')


def prepare(args, rec):
    root = Path(__file__).resolve().parents[1]
    protocol_path = args.protocol.resolve()
    protocol = json.loads(protocol_path.read_text())
    if args.arm not in protocol['arms'] or protocol['last_blocks'] != 32:
        raise ValueError('Arm is not present in the selected frozen protocol')
    config = {**protocol, 'arm': args.arm, **protocol['arms'][args.arm]}
    reference = root / config['reference']['run']
    original = json.loads((reference / 'outputs/result.json').read_text())
    original_config = json.loads((reference / 'inputs/config.json').read_text())
    original_manifest = json.loads((reference / 'run-manifest.json').read_text())
    for item in original_manifest['inputs'] + original_manifest['outputs']:
        if sha(root.parent / item['path']) != item['sha256']:
            raise ValueError('Reference artifact changed: ' + item['path'])
    if sha(root / config['reference']['adapter'] / 'adapters.safetensors') != config['reference']['adapter_sha256']:
        raise ValueError('Reference adapter changed')
    package = root / config['dataset']
    if sha(package / 'manifest.json') != config['dataset_manifest_sha256']:
        raise ValueError('Expanded dataset differs from frozen protocol')
    for item in json.loads((package / 'manifest.json').read_text())['files']:
        if sha(package / item['path']) != item['sha256']:
            raise ValueError('Dataset file changed: ' + item['path'])
    if sha(args.model_dir / 'model.safetensors') != config['base_sha256']:
        raise ValueError('Base weights changed')
    rec.freeze_code_and_environment(config)
    for name in ('run_expanded_sft_depth32_v2.py', 'run_valid_comparison.py', 'corpus_rules.py'):
        shutil.copyfile(root / 'scripts' / name, rec.root / 'inputs' / name)
    shutil.copyfile(protocol_path, rec.root / 'inputs/frozen_protocol.json')
    if json.loads((rec.root / 'inputs/runtime_source_manifest.json').read_text()) != json.loads((reference / 'inputs/runtime_source_manifest.json').read_text()):
        raise ValueError('MLX-VLM source differs from reference runtime')
    rec.manifest['model'] = dict(original_manifest['model'])
    rec.manifest['generation'].update(do_sample=False, temperature=0, top_p=1, seed=42,
        repetition_penalty=1, max_new_tokens=512, eos_token_ids=[248044, 248046],
        other_stop_rules=[], postprocessing='strip outer whitespace only; preserve raw text')
    rec.manifest['command'] = f'{os.sys.executable} scripts/run_expanded_sft_depth32_v2.py --protocol {protocol_path} --arm {args.arm} --run-dir {args.run_dir}'
    rec.save()
    mx.set_memory_limit(16 * 1024**3)
    mx.set_cache_limit(1024**3)
    mx.random.seed(42)
    tokenizer = AutoTokenizer.from_pretrained(str(args.model_dir), local_files_only=True, trust_remote_code=False)
    train = serialize_data(package, tokenizer, 'train_sft')
    valid = serialize_data(package, tokenizer, 'valid')
    canonical = read_jsonl(package / 'canonical/valid.jsonl')
    order = np.random.default_rng(42).permutation(len(train)).tolist()
    ids = [train[i]['segment_id'] for i in order]
    if len(train) != config['train_count'] or len(valid) != 200:
        raise ValueError('Expanded data count differs')
    frozen_valid=root/'data/prepared/ek2-real-v0.1/canonical/valid.jsonl'
    if sha(package/'canonical/valid.jsonl') != sha(frozen_valid):
        raise ValueError('Validation changed')
    if {r['group_id'] for r in train} & {r['group_id'] for r in valid}:
        raise ValueError('Train/validation group overlap')
    write_json(rec.root / 'inputs/training_order.json', {'ids': ids})
    write_json(rec.root / 'inputs/matched_control.json', {
        'reference_manifest_sha256': sha(reference / 'run-manifest.json'),
        'reference_result_sha256': sha(reference / 'outputs/result.json'),
        'dataset_manifest_sha256': sha(package / 'manifest.json'),
        'same_runtime_source': True,'initialization':config['initialization'],
        'train_records':len(train),'expanded_supervised_tokens':sum(r['target_tokens'] for r in train),
        'original_supervised_tokens':original['supervised_tokens_seen'],
        'fresh_optimizer':True,'same_validation':True})
    return root, config, original, tokenizer, train, valid, canonical, order


def run(args, rec):
    root, config, original, tokenizer, train, valid, canonical, order = prepare(args, rec)
    plan_path = root/'configs/resume_rank16_20260924.json'
    resume = json.loads(plan_path.read_text())
    if sha(args.protocol) != resume['protocol_sha256']:
        raise ValueError('Resume training protocol differs')
    parent = root/resume['parent_run']
    for item in resume['files']:
        path = root/item['path']
        if sha(path) != item['sha256'] or path.stat().st_size != item['bytes']:
            raise ValueError('Resume source changed: '+str(path))
    manifest = json.loads((parent/'run-manifest.json').read_text())
    for item in manifest['inputs']+manifest['outputs']:
        if sha(root.parent/item['path']) != item['sha256']:
            raise ValueError('Parent run artifact changed')
    for name in ('training_order.json','config.json','runtime_source_manifest.json'):
        if sha(rec.root/'inputs'/name) != sha(parent/'inputs'/name):
            raise ValueError('Resume environment/config/order differs: '+name)
    shutil.copyfile(plan_path, rec.root/'inputs/resume_provenance.json')
    shutil.copyfile(__file__, rec.root/'inputs'/Path(__file__).name)
    rec.manifest['command'] = f'{os.sys.executable} {__file__} --protocol {args.protocol} --arm {args.arm} --run-dir {args.run_dir}'
    rec.manifest['notes'].append('Logical original run resumed with Adam moments and step2000; steps2001-2321 are recomputed and audited, not counted twice. Prefix logs1-2000 are inherited unchanged.')
    rec.save()
    history = read_jsonl(parent/'logs/train_steps.jsonl')
    resume_step = resume['resume_step']
    if [x['step'] for x in history] != list(range(1,len(history)+1)):
        raise ValueError('Parent step log has gaps')
    if [x['segment_id'] for x in history] != [train[i]['segment_id'] for i in order[:len(history)]]:
        raise ValueError('Parent step ordering differs')
    overlap_audit = []
    rec.event('inputs_verified', arm=args.arm, rank=config['rank'], learning_rate=config['learning_rate'],
              pid=os.getpid(), concurrent_execution_allowed=True, swap=system_memory())
    model = load_model(args.model_dir, lazy=False, strict=True, trust_remote_code=False)
    probe = min(train, key=lambda r: abs(len(r['tokens']) - 150))
    model.eval()
    x = mx.array([probe['tokens']], dtype=mx.int32)
    base_probe_loss = float(loss_fn(model, x, probe['prefix']).item())
    base_probe_tokens = greedy_probe(model, tokenizer, probe)
    info = attach_adapter_depth32(model, rank=config['rank'])
    write_json(rec.root / 'inputs/adapter_modules.json', info)
    model.eval()
    zero_loss = float(loss_fn(model, x, probe['prefix']).item())
    if abs(zero_loss - base_probe_loss) > 1e-7 or info['trainable_parameters'] != 16232448 * config['rank'] // 8:
        raise ValueError('Unexpected zero-adapter behavior or parameter count')
    del x
    if config['initialization'] == 'continue_best_sft':
        adapter = root/config['reference']['adapter']/'adapters.safetensors'
        weights = mx.load(str(adapter))
        if set(weights) != {k for k,_ in tree_flatten(model.trainable_parameters())}:
            raise ValueError('Initializer tensor set differs')
        model.load_weights(list(weights.items()),strict=False)
        mx.eval(model.trainable_parameters())
        del weights
    elif config['initialization'] != 'fresh_base':
        raise ValueError('Unknown initialization')
    initial = {k: np.array(v) for k, v in tree_flatten(model.trainable_parameters())}
    baseline, detail = evaluate(model, valid)
    expected_baseline=original['endpoint_valid_loss'] if config['initialization']=='continue_best_sft' else original['baseline_valid_loss']
    if abs(baseline - expected_baseline) > 1e-7:
        raise ValueError('Reference baseline validation loss not reproduced')
    write_json(rec.root / 'outputs/valid_step_0000.json', {'step': 0, 'loss': baseline, 'rows': detail})
    rec.event('baseline_verified', loss=baseline, trainable_parameters=info['trainable_parameters'])
    optimizer = optim.Adam(learning_rate=config['learning_rate'], betas=[.9, .999], eps=1e-8, bias_correction=True)
    vg = nn.value_and_grad(model, loss_fn)
    destination = root / 'adapters' / rec.manifest['run_id']
    destination.mkdir(exist_ok=False)
    start = time.monotonic()
    seconds_total = weighted_loss = 0.0
    tokens_total = 0
    checkpoints = []
    # Restore the exact saved logical optimizer state; do not initialize new moments.
    checkpoint = root/'adapters'/parent.name/f'step-{resume_step:04d}'
    model.load_weights(str(checkpoint/'adapters.safetensors'), strict=False)
    optimizer.state = tree_unflatten(list(mx.load(str(checkpoint/'optimizer.safetensors')).items()))
    mx.eval(model.trainable_parameters(), optimizer.state)
    if int(optimizer.step.item()) != resume_step:
        raise ValueError('Adam update counter differs from saved checkpoint')
    if abs(float(optimizer.learning_rate.item())-config['learning_rate']) > 1e-11:
        raise ValueError('Restored learning rate differs')
    restored, detail = evaluate(model, valid)
    prior = json.loads((parent/f'outputs/valid_step_{resume_step:04d}.json').read_text())
    if abs(restored-prior['loss']) > resume['checkpoint_validation_atol']:
        raise ValueError('Restored validation loss differs')
    write_json(rec.root/'outputs/resume_check.json', {'step':resume_step,
        'loss':restored,'prior_loss':prior['loss'],'absolute_difference':abs(restored-prior['loss']),
        'adam_step':int(optimizer.step.item()), 'status':'PASS'})
    for step in config['validation_steps']:
        if step > resume_step:
            break
        folder = root/'adapters'/parent.name/f'step-{step:04d}'
        oldval = parent/f'outputs/valid_step_{step:04d}.json'
        shutil.copyfile(oldval,rec.root/'outputs'/oldval.name)
        checkpoints.append({'step':step,'loss':json.loads(oldval.read_text())['loss'],
            'path':str(folder.relative_to(root)), 'sha256':sha(folder/'adapters.safetensors'),
            'optimizer_sha256':sha(folder/'optimizer.safetensors')})
    prefix = history[:resume_step]
    (rec.root/'logs/train_steps.jsonl').write_text(''.join(
        (parent/'logs/train_steps.jsonl').read_text().splitlines(keepends=True)[:resume_step]))
    seconds_total = sum(row['seconds'] for row in prefix)
    weighted_loss = sum(row['loss']*row['supervised_tokens'] for row in prefix)
    tokens_total = sum(row['supervised_tokens'] for row in prefix)
    rec.event('resume_verified', resume_step=resume_step, adam_step=int(optimizer.step.item()),
              prior_logged_steps=len(history), recomputing_overlap=len(history)-resume_step)
    for step, index in enumerate(order, 1):
        if step <= resume_step:
            continue
        row = train[index]
        training_mode_depth32(model)
        t0 = time.monotonic()
        x = mx.array([row['tokens']], dtype=mx.int32)
        loss, grads = vg(model, x, row['prefix'])
        grads, norm = optim.clip_grad_norm(grads, 1.0)
        mx.eval(loss, norm, grads)
        scalar, gradient_norm = float(loss.item()), float(norm.item())
        if not math.isfinite(scalar) or not math.isfinite(gradient_norm):
            raise ValueError('Nonfinite loss or gradient')
        if step <= len(history):
            previous = history[step-1]
            check = {'step':step, 'loss_difference':scalar-previous['loss'],
                'gradient_difference':gradient_norm-previous['gradient_norm_before_clip']}
            for field, actual, atol in (('loss', scalar, resume['overlap_audit_loss_atol']),
                ('gradient_norm_before_clip', gradient_norm, resume['overlap_audit_grad_atol'])):
                if not math.isclose(actual, previous[field], rel_tol=resume['overlap_audit_rtol'], abs_tol=atol):
                    write_json(rec.root/'outputs/resume_overlap_failure.json',check)
                    raise ValueError('Resume overlap parity failed before update: '+str(step)+'/'+field)
            overlap_audit.append(check)
            if step == len(history):
                write_json(rec.root/'outputs/resume_overlap_audit.json',{'status':'PASS',
                    'checks':overlap_audit,'recomputed_updates':len(overlap_audit)})
                rec.event('resume_overlap_verified',steps=len(overlap_audit))
        optimizer.update(model, grads)
        mx.eval(model.trainable_parameters(), optimizer.state)
        elapsed = time.monotonic() - t0
        seconds_total += elapsed
        weighted_loss += scalar * row['target_tokens']
        tokens_total += row['target_tokens']
        record = {'step': step, 'segment_id': row['segment_id'], 'loss': scalar,
                  'gradient_norm_before_clip': gradient_norm, 'seconds': elapsed,
                  'complete_tokens': len(row['tokens']), 'supervised_tokens': row['target_tokens'],
                  'peak_metal_gb': mx.get_peak_memory() / 1e9, 'active_metal_gb': mx.get_active_memory() / 1e9}
        append(rec.root / 'logs/train_steps.jsonl', record)
        if step == 1 or step % 50 == 0 or step == len(order):
            rec.event('training', **record, arm=args.arm, elapsed_seconds=time.monotonic() - start)
        del x, loss, grads, norm
        if step in config['validation_steps']:
            value, detail = evaluate(model, valid)
            write_json(rec.root / f'outputs/valid_step_{step:04d}.json', {'step': step, 'loss': value, 'rows': detail})
            checkpoint = destination / f'step-{step:04d}'
            save_adapter(model, checkpoint / 'adapters.safetensors')
            mx.save_safetensors(str(checkpoint / 'optimizer.safetensors'), dict(tree_flatten(optimizer.state)))
            checkpoints.append({'step': step, 'loss': value, 'path': str(checkpoint.relative_to(root)),
                                'sha256': sha(checkpoint / 'adapters.safetensors'),
                                'optimizer_sha256': sha(checkpoint / 'optimizer.safetensors')})
            rec.event('validation', step=step, loss=value, swap=system_memory())
    training_wall = time.monotonic() - start
    if tokens_total != config['supervised_tokens']:
        raise ValueError('Expanded supervised token count differs')
    selected=min(checkpoints,key=lambda c:(c['loss'],c['step']))
    checkpoint=root/selected['path']
    model.load_weights(str(checkpoint/'adapters.safetensors'),strict=False)
    mx.eval(model.trainable_parameters())
    changed = sum(not np.array_equal(initial[k], np.array(v)) for k, v in tree_flatten(model.trainable_parameters()))
    if changed != info['parameter_tensors']:
        raise ValueError('Some adapter tensors did not update')
    model.eval()
    before_loss = float(loss_fn(model, mx.array([probe['tokens']], dtype=mx.int32), probe['prefix']).item())
    before_tokens = greedy_probe(model, tokenizer, probe)
    peak_training = mx.get_peak_memory() / 1e9
    del initial, vg, optimizer, model
    gc.collect()
    mx.clear_cache()
    model = apply_lora_layers(load_model(args.model_dir, lazy=False, strict=True, trust_remote_code=False), str(checkpoint))
    model.eval()
    after_loss = float(loss_fn(model, mx.array([probe['tokens']], dtype=mx.int32), probe['prefix']).item())
    after_tokens = greedy_probe(model, tokenizer, probe)
    if abs(after_loss - before_loss) > 1e-5 or before_tokens['token_ids'] != after_tokens['token_ids']:
        raise ValueError('Fresh model reload differs')
    rec.event('reload_verified', difference=after_loss-before_loss, greedy_equal=True)
    outputs = []
    for index, (row, reference) in enumerate(zip(valid, canonical), 1):
        output = {'arm': args.arm, 'index': index, 'segment_id': row['segment_id'], 'group_id': row['group_id'],
                  **generate(model, tokenizer, row['tokens'][:row['prefix']], 512)}
        output['format_risk_flags'] = syntax_flags(reference['source'], output['raw_text'].strip())
        append(rec.root / 'outputs/translations.local.jsonl', output)
        outputs.append(output)
        if index % 25 == 0:
            rec.event('validation_generation', done=index, total=200)
    if sha(args.model_dir / 'model.safetensors') != config['base_sha256']:
        raise ValueError('Base weights changed')
    result = {'status': 'PASS', 'arm': args.arm, 'rank': config['rank'], 'learning_rate': config['learning_rate'],
              'steps': len(order),'initialization':config['initialization'],'dataset':config['dataset'], 'supervised_tokens_seen': tokens_total, 'changed_adapter_tensors': changed,
              'trainable_parameters': info['trainable_parameters'], 'training_token_weighted_loss': weighted_loss/tokens_total,
              'baseline_valid_loss': baseline, 'endpoint_valid_loss': checkpoints[-1]['loss'],
              'selected_step': selected['step'],'selected_valid_loss':selected['loss'], 'selection': config['checkpoint_selection'],
              'selected_adapter': str(checkpoint.relative_to(root)), 'checkpoints': checkpoints,
              'training_update_seconds': seconds_total, 'training_validation_wall_seconds': training_wall,
              'peak_training_metal_gb': peak_training, 'process_max_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
              'reload_loss_difference': after_loss-before_loss, 'reload_greedy_equal': True,
              'base_weight_unchanged': True, 'original_base_probe_tokens': base_probe_tokens['token_ids'],
              'translations': len(outputs), 'caps': sum(o['stop_reason']=='max_tokens' for o in outputs),
              'empty': sum(not o['raw_text'].strip() for o in outputs),
              'format_risk_records': sum(bool(o['format_risk_flags']) for o in outputs),
              'COMET_BLEU': 'PENDING_SEPARATE_SCORING', 'test_generation': 'NOT_RUN',
              'resume_parent_run': resume['parent_run'], 'resume_checkpoint_step': resume_step,
              'resume_overlap_audited_updates': len(overlap_audit),
              'timing_scope': 'Update seconds include inherited committed steps1-2000 and new2001-6928; wall seconds cover this resumed attempt only; no isolated energy claim'}
    write_json(rec.root / 'outputs/result.json', result)
    write_json(destination / 'selection.json', result)
    rec.event('complete', arm=args.arm, endpoint_valid_loss=result['endpoint_valid_loss'], translations=len(outputs))
    rec.finish('complete', 'TRAINING_RELOAD_AND_VALIDATION_GENERATION_PASSED_SCORING_PENDING')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--arm', required=True)
    parser.add_argument('--protocol', type=Path, default=Path(__file__).resolve().parents[1] / 'configs/sft_expanded_20260923.json')
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--model-dir', type=Path, default=Path(os.environ.get('LOCAL_MODEL_ROOT', Path.home()/'Models'))/'mlx/Qwen3.5-4B-MLX-4bit')
    args = parser.parse_args()
    rec = Recorder(args.run_dir)
    try:
        run(args, rec)
    except BaseException as error:
        (rec.root/'logs/failure.txt').write_text(traceback.format_exc())
        rec.event('failed', error=type(error).__name__, message=str(error))
        rec.finish('interrupted' if isinstance(error, KeyboardInterrupt) else 'failed', 'NOT_PASSED')
        raise


if __name__ == '__main__':
    main()
