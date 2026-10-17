#!/usr/bin/env python3
"""Matched lower-LR continuation; preserve parent Adam moments and step."""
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
from mlx_vlm.trainer.utils import apply_lora_layers, save_adapter

from corpus_rules import syntax_flags
from run_ek2_sft import evaluate, greedy_probe, loss_fn
from run_expanded_sft_depth32_v2 import attach_adapter_depth32, training_mode_depth32
from run_valid_comparison import generate
from sft_support import Recorder, read_jsonl, serialize_data, sha, system_memory, write_json

ROOT = Path(__file__).resolve().parents[1]


def append(path, value):
    with path.open('a') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, allow_nan=False) + '\n')


def check_files(items, base):
    for item in items:
        path = base / item['path']
        if sha(path) != item['sha256']:
            raise ValueError('Frozen artifact changed: ' + str(path))


def restore_adam(optimizer, folder, config, step):
    saved = dict(mx.load(str(folder / 'optimizer.safetensors')))
    optimizer.state = tree_unflatten(list(saved.items()))
    mx.eval(optimizer.state)
    if int(optimizer.step.item()) != step or abs(float(optimizer.learning_rate.item()) - config['parent_learning_rate']) > 1e-11:
        raise ValueError('Parent Adam counter or learning rate mismatch')
    if optimizer._schedulers:
        raise ValueError('Only constant learning rate is permitted')
    optimizer.learning_rate = config['learning_rate']
    mx.eval(optimizer.state)
    actual = dict(tree_flatten(optimizer.state))
    unchanged = set(actual) == set(saved) and all(
        bool(mx.array_equal(value, actual[key]).item())
        for key, value in saved.items() if key != 'learning_rate')
    if not unchanged or abs(float(optimizer.learning_rate.item()) - config['learning_rate']) > 1e-11:
        raise ValueError('Learning-rate change modified Adam moments or step')
    return {'status': 'PASS', 'step': int(optimizer.step.item()),
            'parent_learning_rate': float(saved['learning_rate'].item()),
            'effective_learning_rate': float(optimizer.learning_rate.item()),
            'unchanged_state_tensors_except_learning_rate': len(saved) - 1,
            'moments_and_counter_exact': True, 'optimizer_reset': False}


def restore(model, optimizer, folder, config, step):
    weights = mx.load(str(folder / 'adapters.safetensors'))
    actual = dict(tree_flatten(model.trainable_parameters()))
    if set(weights) != set(actual) or any(weights[k].shape != v.shape for k, v in actual.items()):
        raise ValueError('Checkpoint adapter layout mismatch')
    model.load_weights(list(weights.items()), strict=False)
    audit = restore_adam(optimizer, folder, config, step)
    mx.eval(model.trainable_parameters(), optimizer.state)
    if not all(bool(mx.array_equal(v, dict(tree_flatten(model.trainable_parameters()))[k]).item()) for k, v in weights.items()):
        raise ValueError('Restored adapter tensor differs')
    return audit


def update(model, optimizer, vg, row):
    training_mode_depth32(model)
    start = time.monotonic()
    x = mx.array([row['tokens']], dtype=mx.int32)
    loss, grads = vg(model, x, row['prefix'])
    grads, norm = optim.clip_grad_norm(grads, 1.0)
    mx.eval(loss, norm, grads)
    scalar, gradient = float(loss.item()), float(norm.item())
    if not math.isfinite(scalar) or not math.isfinite(gradient):
        raise ValueError('Nonfinite loss or gradient; no optimizer update')
    optimizer.update(model, grads)
    mx.eval(model.trainable_parameters(), optimizer.state)
    return scalar, gradient, time.monotonic() - start


def save_state(model, optimizer, folder, step):
    if folder.exists():
        raise ValueError('Refusing to overwrite a checkpoint')
    save_adapter(model, folder / 'adapters.safetensors')
    mx.save_safetensors(str(folder / 'optimizer.safetensors'), dict(tree_flatten(optimizer.state)))
    record = {'step': step, 'path': str(folder.relative_to(ROOT)),
              'sha256': sha(folder / 'adapters.safetensors'),
              'optimizer_sha256': sha(folder / 'optimizer.safetensors'),
              'config_sha256': sha(folder / 'adapter_config.json'),
              'adam_step': int(optimizer.step.item())}
    if record['adam_step'] != step:
        raise ValueError('Checkpoint Adam step mismatch')
    return record


def run(args, rec):
    config = json.loads(args.protocol.read_text())
    matched_first = read_jsonl(ROOT / config['matched_control_run'] / 'logs/train_steps.jsonl')[0]
    parent = ROOT / config['parent_run']
    parent_manifest = json.loads((parent / 'run-manifest.json').read_text())
    if sha(parent / 'run-manifest.json') != config['parent_manifest_sha256'] or parent_manifest['status'] != 'complete':
        raise ValueError('Parent is not the frozen completed run')
    check_files(parent_manifest['inputs'] + parent_manifest['outputs'], ROOT.parent)
    check_files(config['frozen_sources'], ROOT)
    package = ROOT / config['dataset']
    if sha(package / 'manifest.json') != config['dataset_manifest_sha256']:
        raise ValueError('Dataset manifest changed')
    check_files(json.loads((package / 'manifest.json').read_text())['files'], package)
    if sha(args.model_dir / 'model.safetensors') != config['base_sha256']:
        raise ValueError('Base weights changed')
    rec.freeze_code_and_environment(config)
    for name in config['runtime_helpers'] + [Path(__file__).name]:
        shutil.copyfile(ROOT / 'scripts' / name, rec.root / 'inputs' / name)
    shutil.copyfile(args.protocol, rec.root / 'inputs/frozen_protocol.json')
    if sha(rec.root / 'inputs/runtime_source_manifest.json') != sha(parent / 'inputs/runtime_source_manifest.json'):
        raise ValueError('MLX-VLM runtime changed')
    rec.manifest['model'] = parent_manifest['model']
    rec.manifest['generation'] = parent_manifest['generation']
    rec.manifest['command'] = f'{os.sys.executable} {__file__} --protocol {args.protocol} --run-dir {args.run_dir}'
    rec.save()
    mx.set_memory_limit(16 * 1024**3)
    mx.set_cache_limit(1024**3)
    mx.random.seed(config['seed'])
    tokenizer = AutoTokenizer.from_pretrained(str(args.model_dir), local_files_only=True, trust_remote_code=False)
    train = serialize_data(package, tokenizer, 'train_sft')
    valid = serialize_data(package, tokenizer, 'valid')
    canonical = read_jsonl(package / 'canonical/valid.jsonl')
    if len(train) != 6928 or len(valid) != 200 or sum(r['target_tokens'] for r in train) != 193092:
        raise ValueError('Dataset counts or tokenization changed')
    if {r['group_id'] for r in train} & {r['group_id'] for r in valid}:
        raise ValueError('Train/validation overlap')
    rng = np.random.default_rng(config['seed'])
    first = rng.permutation(len(train)).tolist()
    second = rng.permutation(len(train)).tolist()
    if [train[i]['segment_id'] for i in first] != json.loads((parent / 'inputs/training_order.json').read_text())['ids']:
        raise ValueError('Original epoch order not reproduced')
    order = second[:config['additional_steps']]
    order_record = {'inherited_epoch1_ids': [train[i]['segment_id'] for i in first],
                    'epoch2_full_ids': [train[i]['segment_id'] for i in second],
                    'new_ids': [train[i]['segment_id'] for i in order]}
    if order_record != json.loads((ROOT / config['order_file']).read_text()):
        raise ValueError('Order differs from preregistered sequence')
    shutil.copyfile(ROOT / config['order_file'], rec.root / 'inputs/training_orders.json')
    rec.event('inputs_verified', pid=os.getpid(), resume_step=6928, new_updates=len(order),
              checkpoints=config['validation_steps'], swap=system_memory())
    model = load_model(args.model_dir, lazy=False, strict=True, trust_remote_code=False)
    info = attach_adapter_depth32(model, config['rank'])
    write_json(rec.root / 'inputs/adapter_modules.json', info)
    if info != json.loads((parent / 'inputs/adapter_modules.json').read_text()):
        raise ValueError('Adapter module layout differs from parent')
    optimizer = optim.Adam(learning_rate=config['learning_rate'], betas=[.9, .999], eps=1e-8, bias_correction=True)
    initial_adapter = ROOT / config['initial_adapter']
    restore_audit = restore(model, optimizer, initial_adapter, config, 6928)
    write_json(rec.root / 'outputs/learning_rate_restore_check.json', restore_audit)
    value, detail = evaluate(model, valid)
    prior = json.loads((parent / 'outputs/valid_step_6928.json').read_text())
    if abs(value - prior['loss']) > 1e-7:
        raise ValueError('Full restored validation loss differs')
    if [r['segment_id'] for r in detail] != [r['segment_id'] for r in prior['rows']]:
        raise ValueError('Restored validation identity differs')
    max_row_difference = max(abs(a['loss'] - b['loss']) for a, b in zip(detail, prior['rows']))
    if max_row_difference > 1e-6:
        raise ValueError('Restored per-record validation differs')
    write_json(rec.root / 'outputs/resume_check.json', {'status': 'PASS', 'step': 6928,
               'adam_step': int(optimizer.step.item()), 'valid_loss': value,
               'difference': value - prior['loss'], 'max_row_loss_difference': max_row_difference})
    shutil.copyfile(parent / 'outputs/valid_step_6928.json', rec.root / 'outputs/valid_step_6928.json')
    rec.event('resume_verified', adam_step=6928, valid_loss=value, difference=value - prior['loss'])
    vg = nn.value_and_grad(model, loss_fn)
    # One reversible update checks that reloading preserves both the model and Adam.
    smoke_loss, smoke_grad, _ = update(model, optimizer, vg, train[order[0]])
    if abs(smoke_loss - matched_first['loss']) > 1e-7 or abs(smoke_grad - matched_first['gradient_norm_before_clip']) > 1e-5:
        raise ValueError('First pre-update loss/gradient differs from matched high-LR control')
    expected_weights = dict(tree_flatten(model.trainable_parameters()))
    expected_state = dict(tree_flatten(optimizer.state))
    restore(model, optimizer, initial_adapter, config, 6928)
    rec.event('technical_probe_reverted', effective_updates=0, adam_step=int(optimizer.step.item()))
    destination = ROOT / 'adapters' / rec.manifest['run_id']
    destination.mkdir(exist_ok=False)
    base_checkpoint = {'step': 6928, 'epoch': 1.0, 'loss': value,
                       'path': config['initial_adapter'], 'sha256': sha(initial_adapter / 'adapters.safetensors'),
                       'optimizer_sha256': sha(initial_adapter / 'optimizer.safetensors')}
    checkpoints = [base_checkpoint]
    probes = {}
    probe_row = min(train, key=lambda r: abs(len(r['tokens']) - 150))
    start = time.monotonic()
    weighted_loss = update_seconds = 0.0
    tokens_seen = 0
    last_completed = 6928
    try:
        for within, index in enumerate(order, 1):
            step = 6928 + within
            row = train[index]
            if abs(float(optimizer.learning_rate.item()) - config['learning_rate']) > 1e-11:
                raise ValueError('Learning rate drift before update')
            scalar, gradient, elapsed = update(model, optimizer, vg, row)
            if abs(float(optimizer.learning_rate.item()) - config['learning_rate']) > 1e-11:
                raise ValueError('Learning rate drift after update')
            last_completed = step
            if within == 1:
                actual_weights = dict(tree_flatten(model.trainable_parameters()))
                actual_state = dict(tree_flatten(optimizer.state))
                weights_equal = set(actual_weights) == set(expected_weights) and all(bool(mx.array_equal(v, actual_weights[k]).item()) for k, v in expected_weights.items())
                state_equal = set(actual_state) == set(expected_state) and all(bool(mx.array_equal(v, actual_state[k]).item()) for k, v in expected_state.items())
                check = {'status': 'PASS' if weights_equal and state_equal and scalar == smoke_loss and gradient == smoke_grad else 'FAIL',
                         'step': step, 'adapter_tensors_exact': weights_equal, 'adam_tensors_exact': state_equal,
                         'loss_difference': scalar - smoke_loss, 'gradient_difference': gradient - smoke_grad,
                         'matched_high_lr_loss_difference': scalar - matched_first['loss'],
                         'matched_high_lr_gradient_difference': gradient - matched_first['gradient_norm_before_clip'],
                         'discarded_probe_updates': 1, 'effective_new_updates': 1}
                write_json(rec.root / 'outputs/first_update_replay_check.json', check)
                if check['status'] != 'PASS':
                    raise ValueError('Restored first update differs from reversible probe')
                rec.event('first_update_replay_verified', **check)
                del expected_weights, expected_state, actual_weights, actual_state
            tokens_seen += row['target_tokens']
            weighted_loss += scalar * row['target_tokens']
            update_seconds += elapsed
            record = {'step': step, 'epoch': step / 6928, 'step_in_epoch': within,
                      'segment_id': row['segment_id'], 'loss': scalar,
                      'learning_rate': float(optimizer.learning_rate.item()),
                      'gradient_norm_before_clip': gradient, 'seconds': elapsed,
                      'complete_tokens': len(row['tokens']), 'supervised_tokens': row['target_tokens'],
                      'peak_metal_gb': mx.get_peak_memory() / 1e9, 'active_metal_gb': mx.get_active_memory() / 1e9}
            append(rec.root / 'logs/train_steps.jsonl', record)
            if within == 1 or within % 50 == 0 or within == len(order):
                rec.event('training', **record, new_updates=within, target_new_updates=len(order))
            if step in config['validation_steps']:
                loss, details = evaluate(model, valid)
                write_json(rec.root / f'outputs/valid_step_{step}.json', {'step': step, 'loss': loss, 'rows': details})
                checkpoint = save_state(model, optimizer, destination / f'step-{step}', step)
                checkpoint.update(loss=loss, epoch=step / 6928)
                checkpoints.append(checkpoint)
                probe_loss = float(loss_fn(model, mx.array([probe_row['tokens']], dtype=mx.int32), probe_row['prefix']).item())
                probes[step] = {'loss': probe_loss, 'greedy': greedy_probe(model, tokenizer, probe_row)}
                write_json(rec.root / 'outputs/checkpoint_progress.json', checkpoints)
                rec.event('validation', step=step, epoch=step / 6928, loss=loss, swap=system_memory())
            elif within % 500 == 0:
                recovery = save_state(model, optimizer, destination / f'recovery-step-{step}', step)
                append(rec.root / 'outputs/recovery_checkpoints.jsonl', recovery)
        expected_tokens = sum(train[i]['target_tokens'] for i in order)
        if tokens_seen != expected_tokens or int(optimizer.step.item()) != 10392:
            raise ValueError('Continuation token or optimizer accounting differs')
    except BaseException:
        emergency = destination / f'failure-step-{last_completed}'
        try:
            save_state(model, optimizer, emergency, last_completed)
        except BaseException as save_error:
            (rec.root / 'logs/recovery_save_failure.txt').write_text(repr(save_error))
        raise
    training_wall = time.monotonic() - start
    peak_training = mx.get_peak_memory() / 1e9
    selected = min(checkpoints, key=lambda c: (c['loss'], c['step']))
    del model, optimizer, vg
    gc.collect()
    mx.clear_cache()
    generation_results = {}
    for checkpoint in checkpoints[1:]:
        step = checkpoint['step']
        model = apply_lora_layers(load_model(args.model_dir, lazy=False, strict=True, trust_remote_code=False), str(ROOT / checkpoint['path']))
        model.eval()
        probe_loss = float(loss_fn(model, mx.array([probe_row['tokens']], dtype=mx.int32), probe_row['prefix']).item())
        probe_tokens = greedy_probe(model, tokenizer, probe_row)
        if abs(probe_loss - probes[step]['loss']) > 1e-5 or probe_tokens['token_ids'] != probes[step]['greedy']['token_ids']:
            raise ValueError('Fresh checkpoint reload differs: ' + str(step))
        rec.event('reload_verified', step=step, loss_difference=probe_loss - probes[step]['loss'], greedy_equal=True)
        outputs = []
        for index, (row, source) in enumerate(zip(valid, canonical), 1):
            output = {'step': step, 'index': index, 'segment_id': row['segment_id'], 'group_id': row['group_id'],
                      **generate(model, tokenizer, row['tokens'][:row['prefix']], 512)}
            output['format_risk_flags'] = syntax_flags(source['source'], output['raw_text'].strip())
            append(rec.root / f'outputs/step_{step}_translations.local.jsonl', output)
            outputs.append(output)
            if index % 25 == 0:
                rec.event('validation_generation', step=step, done=index, total=200)
        generation_results[str(step)] = {'translations': len(outputs),
            'caps': sum(o['stop_reason'] == 'max_tokens' for o in outputs),
            'empty': sum(not o['raw_text'].strip() for o in outputs),
            'format_risk_records': sum(bool(o['format_risk_flags']) for o in outputs),
            'reload_loss_difference': probe_loss - probes[step]['loss'], 'reload_greedy_equal': True}
        del model
        gc.collect()
        mx.clear_cache()
    if sha(args.model_dir / 'model.safetensors') != config['base_sha256']:
        raise ValueError('Base weights changed')
    check_files(config['frozen_sources'], ROOT)
    result = {'status': 'PASS', 'parent_run': config['parent_run'], 'initial_step': 6928,
              'new_steps': len(order), 'total_steps': 10392, 'new_supervised_tokens': tokens_seen,
              'total_supervised_tokens': 193092 + tokens_seen, 'train_records': 6928,
              'rank': 16, 'last_blocks': 32, 'learning_rate': config['learning_rate'],
              'parent_learning_rate': config['parent_learning_rate'], 'optimizer_moments_preserved': True,
              'matched_control_run': config['matched_control_run'],
              'checkpoints': checkpoints, 'selected_step': selected['step'], 'selected_adapter': selected['path'],
              'selection': config['checkpoint_selection'], 'trainable_parameters': info['trainable_parameters'],
              'continuation_token_weighted_loss': weighted_loss / tokens_seen,
              'training_update_seconds': update_seconds, 'training_validation_wall_seconds': training_wall,
              'peak_training_metal_gb': peak_training,
              'process_max_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
              'generation': generation_results, 'base_weight_unchanged': True,
              'COMET_BLEU_chrF': 'PENDING_SEPARATE_SCORING', 'test_challenge': 'NOT_USED'}
    write_json(rec.root / 'outputs/result.json', result)
    write_json(destination / 'selection.json', result)
    rec.event('complete', selected_step=selected['step'], new_steps=len(order), translations=400)
    rec.finish('complete', 'CONTINUATION_AND_BOTH_CHECKPOINT_GENERATIONS_COMPLETE_SCORING_PENDING')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--protocol', type=Path, required=True)
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--model-dir', type=Path, default=Path.home() / 'Models/mlx/Qwen3.5-4B-MLX-4bit')
    args = parser.parse_args()
    rec = Recorder(args.run_dir)
    try:
        run(args, rec)
    except BaseException as error:
        (rec.root / 'logs/failure.txt').write_text(traceback.format_exc())
        rec.event('failed', error=type(error).__name__, message=str(error))
        rec.finish('interrupted' if isinstance(error, KeyboardInterrupt) else 'failed', 'NOT_PASSED')
        raise


if __name__ == '__main__':
    main()
