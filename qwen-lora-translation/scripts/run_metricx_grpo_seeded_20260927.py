#!/usr/bin/env python3
"""MetricX reward adaptation of the recorded MLX GRPO experiment (v5)."""
import argparse
import gc
import json
import math
import os
from pathlib import Path
import resource
import shutil
import subprocess
import time
import traceback

os.environ.setdefault('HF_HUB_OFFLINE','1')
os.environ.setdefault('TRANSFORMERS_OFFLINE','1')
os.environ.setdefault('TOKENIZERS_PARALLELISM','false')
os.environ['MLX_ENABLE_TF32'] = '0'

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten, tree_map
import numpy as np
from transformers import AutoTokenizer
from mlx_vlm.utils import load_model
from mlx_vlm.trainer.utils import apply_lora_layers, save_adapter

from sft_support import Recorder, read_jsonl, sha, system_memory, write_json
from run_ek2_sft import loss_fn, greedy_probe
from run_expanded_sft_depth32_v2 import attach_adapter_depth32, training_mode_depth32 as training_mode
from run_valid_comparison import generate
from grpo_policy import sample_group, policy_loss, token_logp, check_math
from grpo_client import RewardClient
from grpo_precision import floating_dtypes, promote_floating_parameters, restore_floating_dtypes


def append(path, value):
    with path.open('a') as stream:
        stream.write(json.dumps(value,ensure_ascii=False,allow_nan=False)+'\n')


def load_rows(package, tokenizer, split):
    export = 'train' if split == 'train_grpo' else 'valid'
    canonical = read_jsonl(package/f'canonical/{split}.jsonl')
    exported = read_jsonl(package/f'training/grpo/{export}.jsonl')
    kwargs = json.loads((package/'prompt.json').read_text())['chat_template_kwargs']
    if len(canonical) != len(exported):
        raise ValueError('Mismatched export size')
    rows = []
    for row, sample in zip(canonical,exported):
        if sample['segment_id'] != row['segment_id'] or sample['reference'] != row['target'] or sample['source'] != row['source']:
            raise ValueError('Export alignment mismatch')
        if [m['role'] for m in sample['prompt']] != ['system','user']:
            raise ValueError('Reference leaked into conversation roles')
        prefix = tokenizer.apply_chat_template(sample['prompt'],tokenize=True,return_dict=False,add_generation_prompt=True,**kwargs)
        full = tokenizer.apply_chat_template(sample['prompt']+[{'role':'assistant','content':sample['reference']}],tokenize=True,return_dict=False,add_generation_prompt=False,**kwargs)
        if full[:len(prefix)] != prefix or len(prefix) != row['tokens']['prefix'] or len(full) != row['tokens']['complete'] or len(prefix)+512 > 1024:
            raise ValueError('Template or length differs from frozen export')
        rows.append({**sample,'group_id':row['leakage_group_id'],'prompt_tokens':prefix,
            'tokens':full,'prefix':len(prefix)})
    return rows


def native_evaluate(args, config, checkpoint, rec, step, rows=(), probe=None):
    root = Path(__file__).resolve().parents[1]
    label = f'native_{step:04d}' + ('_probe' if probe else '_valid')
    request = rec.root/f'inputs/{label}.local.json'
    output = rec.root/f'outputs/{label}.local.json'
    write_json(request, {'model_dir':str(args.model_dir.resolve()), 'adapter':str(checkpoint.resolve()),
        'adapter_sha256':sha(checkpoint/'adapters.safetensors'), 'base_sha256':config['base_sha256'],
        'rows':list(rows), 'probe':probe})
    mx.clear_cache()
    rec.event('native_evaluation_started', step=step, records=len(rows), probe=bool(probe))
    with (rec.root/f'logs/{label}.log').open('w') as log:
        subprocess.run([os.sys.executable, str(root/'scripts/grpo_native_eval.py'), '--request', str(request), '--output', str(output)],
            env={**os.environ, 'MLX_ENABLE_TF32':'1'}, stdout=log, stderr=subprocess.STDOUT, check=True)
    result = json.loads(output.read_text())
    if result['records'] != len(rows) or not result['base_hash_unchanged'] or result['MLX_ENABLE_TF32'] != '1':
        raise ValueError('Native evaluation metadata differs')
    return result


def validate(args, config, checkpoint, rows, client, rec, step):
    generated = native_evaluate(args, config, checkpoint, rec, step, rows=rows)['rows']
    response = client.request(op='score',lexical_metrics=True,samples=[{'src':r['source'],'ref':r['reference'],'mt':o['raw_text'].strip()} for r,o in zip(rows,generated)])
    scores = response['scores']
    if len(scores) != len(rows) or len(generated) != len(rows):
        raise ValueError('Incomplete validation scoring')
    for row,score in zip(generated,scores):
        row['MetricX'] = score
    mean = float(np.mean(scores))
    result = {'step':step,'mean_MetricX':mean,'BLEU':response['BLEU'],'chrF':response['chrF'],'records':len(rows),
        'caps':sum(r['stop_reason']=='max_tokens' for r in generated),'rows':generated}
    write_json(rec.root/f'outputs/valid_step_{step:04d}.local.json',result)
    return result


def train(args, rec, client):
    root = Path(__file__).resolve().parents[1]
    protocol_path = args.config.resolve()
    config = json.loads(protocol_path.read_text())
    if config['reward'].get('quality_metric') != 'MetricX-24-Hybrid-Large' or config['reward'].get('output_overflow') != 'preserve_and_fail':
        raise ValueError('This runner requires the declared complete-input MetricX reward')
    if config.get('numerical_policy', {}).get('training_mlx_enable_tf32') != '0':
        raise ValueError('This runner requires explicit full-FP32 matrix arithmetic')
    if args.mode == 'train':
        if args.smoke_run is None:
            raise ValueError('Formal training requires a completed matching smoke')
        smoke_root = args.smoke_run.resolve()
        smoke_manifest = json.loads((smoke_root/'run-manifest.json').read_text())
        smoke = json.loads((smoke_root/'outputs/result.json').read_text())
        if smoke_manifest['status'] != 'complete' or smoke['status'] != 'PASS' or smoke['mode'] != 'smoke' or smoke['arm'] != args.arm:
            raise ValueError('Matching arm smoke did not pass')
        if sha(smoke_root/'inputs/frozen_protocol.json') != sha(protocol_path):
            raise ValueError('Smoke and formal protocol differ')
        for name in ('run_metricx_grpo_seeded_20260927.py','grpo_policy.py','grpo_precision.py','grpo_rewards.py','metricx_reward_worker.py','metricx_rewards.py','grpo_client.py','run_valid_comparison.py','run_ek2_sft.py','grpo_native_eval.py','run_expanded_sft_depth32_v2.py'):
            if sha(smoke_root/'inputs'/name) != sha(root/'scripts'/name):
                raise ValueError('Runner changed since smoke: '+name)
        for section in ('inputs','outputs'):
            for item in smoke_manifest[section]:
                if sha(root.parent/item['path']) != item['sha256']:
                    raise ValueError('Smoke evidence changed: '+item['path'])
    if config['adapter'] != {'rank':16, 'last_blocks':32, 'scale':20, 'dropout':0, 'base_frozen':True}:
        raise ValueError('This separate arm requires the frozen all32 rank16 layout')
    for item in config['initialization_sources']:
        if sha(root/item['path']) != item['sha256']:
            raise ValueError('Stronger SFT initializer changed: '+item['path'])
    sft_rows = read_jsonl(root/config['sft_training_canonical'])
    grpo_rows = read_jsonl(root/'data/prepared/ek2-real-v0.1/canonical/train_grpo.jsonl')
    if len(sft_rows)!=6928 or len(grpo_rows)!=1003:
        raise ValueError('SFT/GRPO training count differs')
    for field in ('segment_id','leakage_group_id'):
        if {r[field] for r in sft_rows}&{r[field] for r in grpo_rows}:
            raise ValueError('Stronger SFT overlaps GRPO data: '+field)
    branch = config['branches'][args.arm]
    config = {**config,'arm':args.arm,'mode':args.mode,'branch':branch}
    package = root/'data/prepared/ek2-real-v0.1'
    manifest = json.loads((package/'manifest.json').read_text())
    for item in manifest['files']:
        if sha(package/item['path']) != item['sha256']:
            raise ValueError('Dataset hash changed: '+item['path'])
    config['dataset_manifest_sha256'] = sha(package/'manifest.json')
    rec.freeze_code_and_environment(config)
    for name in ('run_metricx_grpo_seeded_20260927.py','grpo_policy.py','grpo_precision.py','grpo_rewards.py','metricx_reward_worker.py','metricx_rewards.py','grpo_client.py','run_valid_comparison.py','grpo_native_eval.py','run_expanded_sft_depth32_v2.py'):
        shutil.copyfile(root/'scripts'/name,rec.root/'inputs'/name)
    shutil.copyfile(root/'env/metricx-20260922.lock.txt',rec.root/'inputs/reward_environment.lock.txt')
    shutil.copyfile(root/'reports/metricx-preflight-20260922/metricx_models_device.py',rec.root/'inputs/metricx_models_device.py')
    for name in ('metricx_weights_20260922.local.json','metricx_tokenizer_20260922.local.json'):
        shutil.copyfile(root/'resources'/name,rec.root/'inputs'/name)
    shutil.copyfile(protocol_path,rec.root/'inputs/frozen_protocol.json')
    rec.manifest['model'].update(id=config['model'],revision=config['revision'],tokenizer_id=config['model'],tokenizer_revision=config['revision'],dtype='MLX affine 4-bit packed weights; training floating arithmetic FP32; validation restored to native BF16/FP32',device='Apple Metal GPU')
    rec.manifest['command'] = f'{os.sys.executable} scripts/run_metricx_grpo_seeded_20260927.py --mode {args.mode} --arm {args.arm} --run-dir {args.run_dir} --config {args.config}' + (f' --smoke-run {args.smoke_run}' if args.smoke_run else '')
    rec.manifest['generation'].update(do_sample=True,temperature=.6,top_p=1,seed=config['seed'],max_new_tokens=512,eos_token_ids=[248044,248046],postprocessing='outer whitespace strip for rewards only; raw text and all sampled tokens retained')
    rec.save()
    write_json(rec.root/'inputs/objective_math_checks.json',check_math())
    mx.set_memory_limit(config['runtime']['mlx_memory_limit_bytes'])
    mx.set_cache_limit(config['runtime']['mlx_cache_limit_bytes'])
    mx.random.seed(config['seed'])
    tokenizer = AutoTokenizer.from_pretrained(str(args.model_dir),local_files_only=True,trust_remote_code=False)
    rows = load_rows(package,tokenizer,'train_grpo')
    valid = load_rows(package,tokenizer,'valid')
    if len(rows)!=1003 or len(valid)!=200 or {r['group_id'] for r in rows}&{r['group_id'] for r in valid}:
        raise ValueError('Unexpected count or leakage group overlap')
    if sha(args.model_dir/'model.safetensors') != config['base_sha256']:
        raise ValueError('Base model hash differs')
    order = np.random.default_rng(config['seed']).permutation(len(rows)).tolist()
    if args.mode=='smoke':
        longest = max(range(len(rows)),key=lambda i:len(rows[i]['prompt_tokens']))
        regression = [i for i,r in enumerate(rows) if r['segment_id'] in config['technical_smoke'].get('regression_source_ids',[])]
        prefix_order = list(dict.fromkeys([longest]+regression))
        order = prefix_order+[i for i in order if i not in prefix_order][:config['technical_smoke']['groups']-len(prefix_order)]
    write_json(rec.root/'inputs/training_order.json',{'ids':[rows[i]['segment_id'] for i in order]})
    write_json(rec.root/'inputs/prompt_audit.json',{'rows':len(rows),'valid':len(valid),'prefix_max':max(r['prefix'] for r in rows),'max_total_tokens':max(r['prefix'] for r in rows)+512,'reference_in_prompt':False,'test_texts_read':False})
    rec.event('inputs_verified',arm=args.arm,groups=len(order),candidates_per_group=4,worker=client.ready,swap=system_memory())
    model = load_model(args.model_dir,lazy=False,strict=True,trust_remote_code=False)
    info = attach_adapter_depth32(model, config['adapter']['rank'])
    write_json(rec.root/'inputs/adapter_modules.json',info)
    if branch['initialization']=='sft':
        initial_path = root/config['sft_adapter']/'adapters.safetensors'
        if sha(initial_path)!=config['sft_adapter_sha256']:
            raise ValueError('Initial SFT adapter hash differs')
        weights = mx.load(str(initial_path))
        if set(weights)!={k for k,_ in tree_flatten(model.trainable_parameters())}:
            raise ValueError('SFT adapter tensor set differs')
        current_parameters = dict(tree_flatten(model.trainable_parameters()))
        if any(weights[k].shape != current_parameters[k].shape for k in weights):
            raise ValueError('Stronger SFT adapter tensor shapes differ')
        model.load_weights(list(weights.items()),strict=False)
        mx.eval(model.trainable_parameters())
        del weights
    initial = {k:np.array(v) for k,v in tree_flatten(model.trainable_parameters())}
    native_dtypes = floating_dtypes(model)
    native_probe = rows[order[0]]
    model.eval()
    native_before = float(loss_fn(model,mx.array([native_probe['tokens']],dtype=mx.int32),native_probe['prefix']).item())
    precision = promote_floating_parameters(model)
    restore_floating_dtypes(model,native_dtypes)
    native_after = float(loss_fn(model,mx.array([native_probe['tokens']],dtype=mx.int32),native_probe['prefix']).item())
    if native_before != native_after:
        raise ValueError('Precision round trip changed native forward loss')
    promote_floating_parameters(model)
    precision.update(native_loss_before=native_before,native_loss_after=native_after,native_round_trip_exact=True,
                     native_dtypes={k:str(v) for k,v in native_dtypes.items()})
    write_json(rec.root/'inputs/precision_policy.json',precision)
    rec.event('precision_verified',native_loss=native_before,packed_tensors_unchanged=precision['packed_integer_tensors_unchanged'])
    optimizer = optim.AdamW(learning_rate=config['optimizer']['learning_rate'],betas=[.9,.999],eps=1e-8,weight_decay=.01,bias_correction=True)
    value_grad = nn.value_and_grad(model,policy_loss)
    destination = root/'adapters'/rec.manifest['run_id']
    destination.mkdir(exist_ok=False)
    best_score, best_step, best_path = math.inf,None,None
    checkpoints, updates, zero_groups = [],0,0
    start = time.monotonic()
    parity_max, parity_mean_max = 0.0,0.0
    def preserve_failure_state():
        recovery = destination/'failure-last-completed-update'
        if not recovery.exists():
            save_adapter(model,recovery/'adapters.safetensors')
            mx.save_safetensors(str(recovery/'optimizer.safetensors'),dict(tree_flatten(optimizer.state)))
            write_json(recovery/'recovery.json',{'source_step_in_progress':step,
                'optimizer_updates':updates,'zero_variance_groups':zero_groups,
                'adapter_sha256':sha(recovery/'adapters.safetensors'),
                'optimizer_sha256':sha(recovery/'optimizer.safetensors'),
                'note':'Failure recovery, not a selected result; inspect full error before any resume'})
    rec.preserve_failure_state = preserve_failure_state
    for step,index in enumerate(order,1):
        row, t0 = rows[index],time.monotonic()
        candidates = sample_group(model,tokenizer,row['prompt_tokens'],4,.6,512,config['seed']+step)
        append(rec.root/'outputs/unscored_rollouts.local.jsonl',{'step':step,
            'segment_id':row['segment_id'],'source':row['source'],'reference':row['reference'],
            'prompt_tokens':row['prompt_tokens'],'candidates':candidates})
        try:
            rewards = client.request(op='reward',source=row['source'],reference=row['reference'],
                candidates=[c['raw_text'] for c in candidates],diversity_weight=branch['diversity_weight'],
                output_overflow_policy=config['reward']['output_overflow'])
        except Exception:
            write_json(rec.root/'outputs/unscored_failure_group.local.json',{'step':step,
                'segment_id':row['segment_id'],'source':row['source'],'reference':row['reference'],
                'prompt_tokens':row['prompt_tokens'],'candidates':candidates})
            recovery = destination/f'failure-before-step-{step:04d}'
            recovery.mkdir(exist_ok=False)
            save_adapter(model,recovery/'adapters.safetensors')
            mx.save_safetensors(str(recovery/'optimizer.safetensors'),dict(tree_flatten(optimizer.state)))
            raise
        for candidate,reward in zip(candidates,rewards['candidates']):
            candidate.update(reward)
        append(rec.root/'outputs/rollouts.local.jsonl',{'step':step,'segment_id':row['segment_id'],'source':row['source'],'reference':row['reference'],'prompt_tokens':row['prompt_tokens'],'candidates':candidates})
        training_mode(model)
        accumulated = None
        losses, ratios, clipped, mean_deltas, parity = [],[],[],[],[]
        # A real sampler/teacher-forcing equivalence check on every smoke candidate.
        if args.mode=='smoke':
            for candidate in candidates:
                x = mx.array([row['prompt_tokens']+candidate['completion_ids']],dtype=mx.int32)
                lp = np.array(token_logp(model,x,row['prefix'],.6))
                delta = np.abs(lp-np.array(candidate['old_logp']))
                parity.append({'max_abs':float(delta.max()),'mean_abs':float(delta.mean())})
                parity_max,parity_mean_max = max(parity_max,float(delta.max())),max(parity_mean_max,float(delta.mean()))
                del x,lp
            if parity_max>.05 or parity_mean_max>.005:
                write_json(rec.root/'outputs/probability_parity_failure.json',{'step':step,'rows':parity})
                raise ValueError('Sampled policy and training forward probabilities exceed frozen tolerance')
        if rewards['zero_variance']:
            norm_value,loss_value = 0.0,0.0
            zero_groups += 1
        else:
            for candidate in candidates:
                x = mx.array([row['prompt_tokens']+candidate['completion_ids']],dtype=mx.int32)
                old = mx.array(candidate['old_logp'],dtype=mx.float32)
                (loss,(delta,clip_fraction,mean_delta)),grads = value_grad(model,x,row['prefix'],old,candidate['advantage'],.6)
                mx.eval(loss,delta,clip_fraction,mean_delta,grads)
                losses.append(float(loss.item()));ratios.append(float(delta.item()));clipped.append(float(clip_fraction.item()));mean_deltas.append(float(mean_delta.item()))
                if not all(math.isfinite(value) for value in (losses[-1],ratios[-1],clipped[-1],mean_deltas[-1])):
                    raise ValueError('Nonfinite policy loss or ratio')
                if ratios[-1] > .05 or mean_deltas[-1] > .005:
                    write_json(rec.root/'outputs/probability_parity_failure.json',{'step':step,'max_abs':ratios[-1],'mean_abs':mean_deltas[-1],'updates_applied_before_failure':updates})
                    raise ValueError('Policy probability mismatch before optimizer update')
                accumulated = tree_map(lambda g:g/4,grads) if accumulated is None else tree_map(lambda a,g:a+g/4,accumulated,grads)
                mx.eval(accumulated)
                del x,old,loss,delta,clip_fraction,mean_delta,grads
            accumulated,norm = optim.clip_grad_norm(accumulated,1.0)
            mx.eval(accumulated,norm)
            norm_value = float(norm.item())
            if not math.isfinite(norm_value):
                raise ValueError('Nonfinite accumulated gradient')
            learning_rate = config['optimizer']['learning_rate']*(1-(step-1)/1003)
            optimizer.learning_rate = learning_rate
            optimizer.update(model,accumulated)
            mx.eval(model.trainable_parameters(),optimizer.state)
            updates += 1
            loss_value = float(np.mean(losses))
            del accumulated,norm
        metrics = {'step':step,'segment_id':row['segment_id'],'optimizer_updates':updates,'zero_variance_groups':zero_groups,
            'mean_reward':rewards['mean_reward'],'reward_std':rewards['reward_std'],'loss':loss_value,
            'gradient_norm_before_clip':norm_value,'learning_rate':config['optimizer']['learning_rate']*(1-(step-1)/1003),
            'sampling_seconds':candidates[0]['group_sampling_seconds'],'reward_seconds':rewards['seconds'],
            'seconds':time.monotonic()-t0,'completion_tokens':sum(len(c['completion_ids']) for c in candidates),
            'caps':sum(c['stop_reason']=='max_tokens' for c in candidates),'empty':sum(c['empty'] for c in candidates),
            'max_metricx_formatted_tokens':max(c['metricx_formatted_tokens'] for c in candidates),
            'max_logp_difference':max(ratios,default=0.0),'mean_clipped_fraction':float(np.mean(clipped)) if clipped else 0.0,
            'max_candidate_mean_logp_difference':max(mean_deltas,default=0.0),
            'peak_metal_gb':mx.get_peak_memory()/1e9,'active_metal_gb':mx.get_active_memory()/1e9,
            **{f'mean_{name}':float(np.mean([c[name] for c in candidates if c[name] is not None]))
               if any(c[name] is not None for c in candidates) else None
               for name in ('metricx_raw','quality','bleu','diversity','length')}}
        append(rec.root/'logs/train_steps.jsonl',metrics)
        if step==1 or step%10==0 or step==len(order):
            rec.event('training',arm=args.arm,groups_total=len(order),elapsed_seconds=time.monotonic()-start,**metrics)
        if args.mode=='train' and step in config['validation']['steps']:
            checkpoint = destination/f'step-{step:04d}'
            save_adapter(model,checkpoint/'adapters.safetensors')
            mx.save_safetensors(str(checkpoint/'optimizer.safetensors'),dict(tree_flatten(optimizer.state)))
            validation = validate(args,config,checkpoint,valid,client,rec,step)
            checkpoints.append({'step':step,'valid_MetricX':validation['mean_MetricX'],'valid_BLEU':validation['BLEU'],'valid_chrF':validation['chrF'],'path':str(checkpoint.relative_to(root)),'sha256':sha(checkpoint/'adapters.safetensors')})
            if validation['mean_MetricX'] < best_score:
                best_score,best_step,best_path = validation['mean_MetricX'],step,checkpoint
            rec.event('validation',step=step,arm=args.arm,MetricX=validation['mean_MetricX'],BLEU=validation['BLEU'],chrF=validation['chrF'],selected_step=best_step,caps=validation['caps'])
    changed = [k for k,v in tree_flatten(model.trainable_parameters()) if not np.array_equal(initial[k],np.array(v))]
    if not changed or updates==0:
        raise ValueError('No adapter updates observed')
    if args.mode=='smoke':
        best_step,best_path = len(order),destination/f'step-{len(order):04d}'
        save_adapter(model,best_path/'adapters.safetensors')
        mx.save_safetensors(str(best_path/'optimizer.safetensors'),dict(tree_flatten(optimizer.state)))
        checkpoints.append({'step':best_step,'path':str(best_path.relative_to(root)),'sha256':sha(best_path/'adapters.safetensors')})
    else:
        model.load_weights(str(best_path/'adapters.safetensors'),strict=False)
    rec.preserve_failure_state = None
    probe = rows[order[-1]]
    restore_floating_dtypes(model,native_dtypes)
    model.eval()
    before_loss = float(loss_fn(model,mx.array([probe['tokens']],dtype=mx.int32),probe['prefix']).item())
    before_tokens = greedy_probe(model,tokenizer,probe)
    del initial,value_grad,optimizer,model
    gc.collect();mx.clear_cache()
    model = load_model(args.model_dir,lazy=False,strict=True,trust_remote_code=False)
    model = apply_lora_layers(model,str(best_path));model.eval()
    after_loss = float(loss_fn(model,mx.array([probe['tokens']],dtype=mx.int32),probe['prefix']).item())
    after_tokens = greedy_probe(model,tokenizer,probe)
    if abs(before_loss-after_loss)>1e-5 or before_tokens['token_ids']!=after_tokens['token_ids']:
        raise ValueError('Fresh adapter reload differs')
    if sha(args.model_dir/'model.safetensors')!=config['base_sha256']:
        raise ValueError('Base weight file modified')
    del model
    gc.collect(); mx.clear_cache()
    native_probe_result = native_evaluate(args,config,best_path,rec,best_step,probe=probe)
    result = {'status':'PASS','mode':args.mode,'arm':args.arm,'groups':len(order),'rollouts':len(order)*4,
        'optimizer_updates':updates,'zero_variance_groups':zero_groups,'changed_adapter_tensors':len(changed),
        'selected_step':best_step,'selected_adapter':str(best_path.relative_to(root)),
        'selected_valid_MetricX':best_score if args.mode=='train' else None,'checkpoints':checkpoints,
        'reload_loss_difference':after_loss-before_loss,'reload_greedy_tokens_equal':True,'base_hash_unchanged':True,
        'smoke_max_logp_difference':parity_max if args.mode=='smoke' else None,
        'smoke_max_mean_logp_difference':parity_mean_max if args.mode=='smoke' else None,
        'training_floating_dtype':'float32','validation_floating_dtype':'native checkpoint BF16/FP32',
        'training_mlx_enable_tf32':'0', 'evaluation_mlx_enable_tf32':'1',
        'native_subprocess_reload':native_probe_result['probe'],
        'native_precision_round_trip_exact':True,
        'peak_metal_gb':mx.get_peak_memory()/1e9,'process_max_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        'training_validation_reload_seconds':time.monotonic()-start,'test_generated':False,'swap_at_end':system_memory()}
    write_json(rec.root/'outputs/reload_probe.local.json',after_tokens)
    write_json(rec.root/'outputs/result.json',result)
    write_json(destination/'selection.json',result)
    rec.event('complete',arm=args.arm,mode=args.mode,groups=len(order),selected_step=best_step,selected_valid_MetricX=result['selected_valid_MetricX'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir',type=Path,required=True)
    parser.add_argument('--arm',choices=('G',),required=True)
    parser.add_argument('--mode',choices=('smoke','train'),required=True)
    parser.add_argument('--config',type=Path,default=Path(__file__).resolve().parents[1]/'configs/grpo_strong_v2_rank16_low_lr_20260924.json')
    parser.add_argument('--smoke-run',type=Path)
    parser.add_argument('--model-dir',type=Path,default=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/'mlx/Qwen3.5-4B-MLX-4bit')
    args = parser.parse_args();rec = Recorder(args.run_dir);client = None
    try:
        root = Path(__file__).resolve().parents[1]
        client = RewardClient(root,rec.root/'logs/reward_worker.log','mps',metric='metricx')
        train(args,rec,client)
        client.close();client = None
        rec.finish('complete','GRPO_TECHNICAL_PASS' if args.mode=='smoke' else 'TRAINING_COMPLETE_VALIDATION_SELECTED')
    except BaseException as error:
        (rec.root/'logs/failure.txt').write_text(traceback.format_exc())
        if getattr(rec,'preserve_failure_state',None) is not None:
            try:
                rec.preserve_failure_state()
            except BaseException as recovery_error:
                (rec.root/'logs/recovery_save_failure.txt').write_text(repr(recovery_error))
        rec.event('failed',error=type(error).__name__,message=str(error))
        if client is not None:
            try:
                client.close()
            except Exception as cleanup_error:
                rec.event('cleanup_failed',error=type(cleanup_error).__name__)
        rec.finish('interrupted' if isinstance(error,KeyboardInterrupt) else 'failed','NOT_PASSED')
        raise


if __name__=='__main__':
    main()
