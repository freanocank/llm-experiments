#!/usr/bin/env python3
"""Offline text-only Qwen3.5 SFT using installed MLX-VLM model/LoRA modules.

Consumes only frozen SFT train/validation exports. A technical smoke is a
separate adapter; formal training always starts with fresh LoRA parameters.
"""

import argparse
import gc
import json
import math
import os
from pathlib import Path
import resource
import time
import traceback

os.environ.setdefault('HF_HUB_OFFLINE','1')
os.environ.setdefault('TRANSFORMERS_OFFLINE','1')
os.environ.setdefault('TOKENIZERS_PARALLELISM','false')

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten
import numpy as np
from transformers import AutoTokenizer
from mlx_vlm.utils import load_model
from mlx_vlm.trainer.adapter_utils import linear_to_lora_layers
from mlx_vlm.trainer.lora_layers import LoRALinear
from mlx_vlm.trainer.utils import apply_lora_layers, save_adapter

from sft_support import Recorder, serialize_data, sha, system_memory, write_json


def loss_fn(model, tokens, prefix):
    # Position prefix-1 predicts the first target token at position prefix.
    # No prompt token contributes to this loss. Batch size is fixed at one,
    # with no padding, packing or sequence truncation.
    logits = model.language_model(tokens[:, :-1]).logits[:, prefix-1:, :].astype(mx.float32)
    targets = tokens[:, prefix:]
    return nn.losses.cross_entropy(logits,targets,reduction='mean')


def training_mode(model):
    model.train()
    # No gradient is required through the frozen prefix of the model. Its
    # inference kernels remain enabled; trained layers use differentiable ops.
    for layer in model.layers[:-16]:
        layer.eval()


def evaluate(model, rows):
    model.eval()
    weighted = 0.0
    count = 0
    losses = []
    for row in rows:
        value = loss_fn(model,mx.array([row['tokens']],dtype=mx.int32),row['prefix'])
        mx.eval(value)
        value = float(value.item())
        if not math.isfinite(value):
            raise ValueError('Nonfinite evaluation loss')
        weighted += value * row['target_tokens']
        count += row['target_tokens']
        losses.append({'segment_id':row['segment_id'],'target_tokens':row['target_tokens'],'loss':value})
    return weighted/count, losses


def greedy_probe(model, tokenizer, row, max_tokens=64):
    model.eval()
    cache = model.language_model.make_cache()
    inputs = mx.array([row['tokens'][:row['prefix']]],dtype=mx.int32)
    output = []
    stopped = False
    for _ in range(max_tokens):
        logits = model.language_model(inputs,cache=cache).logits
        next_token = int(mx.argmax(logits[0,-1]).item())
        if next_token in (248044,248046):
            stopped = True
            break
        output.append(next_token)
        inputs = mx.array([[next_token]],dtype=mx.int32)
    del cache
    return {'segment_id':row['segment_id'],'token_ids':output,'text':tokenizer.decode(output,skip_special_tokens=False),'eos':stopped,'hit_cap':not stopped}


def attach_adapter(model, rank=8):
    model.freeze()
    settings = {'rank':rank,'dropout':0.0,'scale':20.0}
    linear_to_lora_layers(model,16,settings)
    keys = [name for name,module in model.named_modules() if isinstance(module,LoRALinear)]
    if not keys or any(not k.startswith('language_model.model.layers.') or int(k.split('.')[3])<16 for k in keys):
        raise ValueError('LoRA target outside final 16 language blocks')
    params = tree_flatten(model.trainable_parameters())
    if any(not name.endswith(('.lora_a','.lora_b')) for name,_ in params):
        raise ValueError('Unexpected trainable base parameter')
    model.config.lora = {'fine_tune_type':'lora','num_layers':16,'lora_parameters':{**settings,'keys':keys}}
    mx.eval(model.trainable_parameters())
    return {'modules':keys,'parameter_tensors':len(params),'trainable_parameters':sum(v.size for _,v in params),'tensor_shapes':{k:list(v.shape) for k,v in params}}


def run(args, rec):
    experiment = Path(__file__).resolve().parents[1]
    package = experiment/'data/prepared/ek2-real-v0.1'
    manifest = json.loads((package/'manifest.json').read_text())
    if manifest['status'] != 'FROZEN_AUTOMATIC_CURATION_AUDIT_PASS':
        raise ValueError('Dataset not frozen')
    for item in manifest['files']:
        p = package/item['path']
        if sha(p) != item['sha256']:
            raise ValueError('Dataset hash changed: '+item['path'])
    config = {
        'mode':args.mode,'model':'mlx-community/Qwen3.5-4B-MLX-4bit',
        'revision':'32f3e8ecf65426fc3306969496342d504bfa13f3',
        'dataset':'ek2-real-v0.1','dataset_manifest_sha256':sha(package/'manifest.json'),
        'seed':42,'rank':8,'last_blocks':16,'lora_scale':20.0,'lora_dropout':0.0,
        'optimizer':'MLX Adam','learning_rate':1e-5,'betas':[0.9,0.999],'epsilon':1e-8,'bias_correction':True,
        'gradient_clip_norm':1.0,'batch_size':1,'gradient_accumulation':1,'epochs':1,
        'max_seq_length':1024,'mask':'exact assistant suffix from non-thinking chat template',
        'gradient_checkpointing':False,'resume_adapter':None,'test_access':'hashes only; no test prompts, targets or model outputs used',
        'validation_schedule':'step 0, 250, 500, 750, 1006; full 200 records; assistant-token weighted mean',
        'selection':'lowest validation loss among trained checkpoints, earliest on ties',
        'shuffle':'numpy.default_rng(42).permutation; one epoch',
        'smoke':'ten training updates, includes longest training example; discard adapter before formal training',
        'metal_memory_limit_bytes':16*1024**3,'metal_cache_limit_bytes':1024**3,
    }
    rec.freeze_code_and_environment(config)
    rec.manifest['model'].update(id=config['model'],revision=config['revision'],tokenizer_id=config['model'],tokenizer_revision=config['revision'],dtype='MLX affine 4-bit; LoRA float32',device='Apple Metal GPU')
    rec.manifest['command'] = f'{os.sys.executable} scripts/run_ek2_sft.py --mode {args.mode} --run-dir {args.run_dir} --model-dir {args.model_dir}'
    rec.save()
    mx.set_cache_limit(config['metal_cache_limit_bytes'])
    mx.set_memory_limit(config['metal_memory_limit_bytes'])
    mx.random.seed(42)
    tokenizer = AutoTokenizer.from_pretrained(str(args.model_dir),local_files_only=True,trust_remote_code=False)
    train = serialize_data(package,tokenizer,'train_sft')
    valid = serialize_data(package,tokenizer,'valid')
    if len(train)!=1006 or len(valid)!=200 or {r['group_id'] for r in train}&{r['group_id'] for r in valid}:
        raise ValueError('Unexpected count or train/valid overlap')
    order = np.random.default_rng(42).permutation(len(train)).tolist()
    if args.mode=='smoke':
        longest = max(range(len(train)),key=lambda i:len(train[i]['tokens']))
        order = [longest]+[i for i in order if i!=longest][:9]
    write_json(rec.root/'inputs/training_order.json',{'ids':[train[i]['segment_id'] for i in order]})
    write_json(rec.root/'inputs/data_audit.json',{'train':len(train),'valid':len(valid),'prefix_mismatches':0,'target_truncations':0,'train_complete_max':max(len(r['tokens']) for r in train),'valid_complete_max':max(len(r['tokens']) for r in valid),'loss_start':'prefix-1 predicts full[prefix]','supervised_count_matches':True})
    weights = args.model_dir/'model.safetensors'
    model_sha = sha(weights)
    if model_sha != '5fb9acd0246866381cf8c5c354c6db1019f6498eec4ccb4f5edcc71ffeacb2db':
        raise ValueError('Base weight hash differs from selected checkpoint')
    rec.event('inputs_verified',train=len(train),valid=len(valid),steps=len(order),swap=system_memory())
    begin = time.monotonic()
    model = load_model(args.model_dir,lazy=False,strict=True,trust_remote_code=False)
    rec.event('model_loaded',seconds=time.monotonic()-begin,active_gb=mx.get_active_memory()/1e9)
    probe = min(train,key=lambda r:abs(len(r['tokens'])-150))
    probe_x = mx.array([probe['tokens']],dtype=mx.int32)
    model.eval()
    base_loss = float(loss_fn(model,probe_x,probe['prefix']).item())
    base_tokens = greedy_probe(model,tokenizer,probe)
    write_json(rec.root/'outputs/base_probe.local.json',base_tokens)
    info = attach_adapter(model)
    write_json(rec.root/'inputs/adapter_modules.json',info)
    model.eval()
    zero_loss = float(loss_fn(model,probe_x,probe['prefix']).item())
    if abs(zero_loss-base_loss)>1e-5:
        raise ValueError('Zero-initialized LoRA does not match original forward')
    rec.event('adapter_initialized',**{k:v for k,v in info.items() if k!='modules' and k!='tensor_shapes'},zero_adapter_loss_difference=zero_loss-base_loss,probe_loss=base_loss)
    del probe_x
    initial_weights = {k:np.array(v) for k,v in tree_flatten(model.trainable_parameters())}
    if args.mode=='train':
        v, detail = evaluate(model,valid)
        write_json(rec.root/'outputs/valid_step_0000.json',{'step':0,'loss':v,'rows':detail})
        rec.event('validation',step=0,loss=v,baseline=True)
        baseline_valid = v
    else:
        baseline_valid = None
    optimizer = optim.Adam(learning_rate=1e-5,betas=[0.9,0.999],eps=1e-8,bias_correction=True)
    value_and_grad = nn.value_and_grad(model,loss_fn)
    best_loss, best_step, best_path = float('inf'),None,None
    adapter_root = experiment/'adapters'/rec.manifest['run_id']
    adapter_root.mkdir(exist_ok=False)
    train_start = time.monotonic()
    supervised = 0
    grad_seen = False
    checkpoint_records = []
    for step,index in enumerate(order,1):
        row = train[index]
        training_mode(model)
        x = mx.array([row['tokens']],dtype=mx.int32)
        t0 = time.monotonic()
        loss,grads = value_and_grad(model,x,row['prefix'])
        grads,norm = optim.clip_grad_norm(grads,1.0)
        # Validate before applying an update, including all gradients via norm.
        mx.eval(loss,norm,grads)
        scalar,n = float(loss.item()),float(norm.item())
        if not math.isfinite(scalar) or not math.isfinite(n):
            raise ValueError(f'Nonfinite loss or gradients at step {step}')
        grad_seen |= n>0
        optimizer.update(model,grads)
        mx.eval(model.trainable_parameters(),optimizer.state)
        elapsed = time.monotonic()-t0
        supervised += row['target_tokens']
        record = {'step':step,'segment_id':row['segment_id'],'loss':scalar,'gradient_norm_before_clip':n,'seconds':elapsed,'complete_tokens':len(row['tokens']),'supervised_tokens':row['target_tokens'],'peak_metal_gb':mx.get_peak_memory()/1e9,'active_metal_gb':mx.get_active_memory()/1e9}
        with (rec.root/'logs/train_steps.jsonl').open('a') as f:
            f.write(json.dumps(record)+'\n')
        if step==1 or step%10==0 or step==len(order):
            rec.event('training',**record,steps_total=len(order),elapsed_training_seconds=time.monotonic()-train_start)
        del loss,grads,norm,x
        if args.mode=='train' and step in (250,500,750,len(order)):
            v,detail = evaluate(model,valid)
            write_json(rec.root/f'outputs/valid_step_{step:04d}.json',{'step':step,'loss':v,'rows':detail})
            checkpoint = adapter_root/f'step-{step:04d}'
            save_adapter(model,checkpoint/'adapters.safetensors')
            checkpoint_records.append({'step':step,'loss':v,'path':str(checkpoint.relative_to(experiment)),'sha256':sha(checkpoint/'adapters.safetensors')})
            if v<best_loss:
                best_loss,best_step,best_path = v,step,checkpoint
            rec.event('validation',step=step,loss=v,selected_best_step=best_step,swap=system_memory())
    if not grad_seen:
        raise ValueError('No nonzero gradients observed')
    trained_params = tree_flatten(model.trainable_parameters())
    changed = [k for k,v in trained_params if not np.array_equal(initial_weights[k],np.array(v))]
    if not changed:
        raise ValueError('Adapter tensors did not change')
    model.eval()
    if args.mode=='smoke':
        best_path = adapter_root/'step-0010'
        save_adapter(model,best_path/'adapters.safetensors')
        best_step = 10
        checkpoint_records.append({'step':10,'loss':None,'path':str(best_path.relative_to(experiment)),'sha256':sha(best_path/'adapters.safetensors')})
    else:
        model.load_weights(str(best_path/'adapters.safetensors'),strict=False)
    x = mx.array([probe['tokens']],dtype=mx.int32)
    selected_loss = float(loss_fn(model,x,probe['prefix']).item())
    adapted_tokens = greedy_probe(model,tokenizer,probe)
    write_json(rec.root/'outputs/adapter_probe.local.json',adapted_tokens)
    del x,initial_weights,trained_params,value_and_grad,optimizer,model
    gc.collect();mx.clear_cache()
    reloaded = load_model(args.model_dir,lazy=False,strict=True,trust_remote_code=False)
    reloaded = apply_lora_layers(reloaded,str(best_path))
    reloaded.eval()
    reload_loss = float(loss_fn(reloaded,mx.array([probe['tokens']],dtype=mx.int32),probe['prefix']).item())
    reload_tokens = greedy_probe(reloaded,tokenizer,probe)
    if abs(reload_loss-selected_loss)>1e-5 or reload_tokens['token_ids']!=adapted_tokens['token_ids']:
        raise ValueError('Fresh model adapter reload differs from in-memory checkpoint')
    unchanged = sha(weights)==model_sha
    if not unchanged:
        raise ValueError('Base model file was modified')
    result = {'status':'PASS','mode':args.mode,'steps':len(order),'train_examples':len(order),'supervised_tokens_seen':supervised,'changed_adapter_tensors':len(changed),'trainable_parameters':info['trainable_parameters'],'baseline_valid_loss':baseline_valid,'selected_valid_loss':best_loss if args.mode=='train' else None,'selected_step':best_step,'selected_adapter':str(best_path.relative_to(experiment)),'checkpoints':checkpoint_records,'probe_base_loss':base_loss,'probe_selected_loss':selected_loss,'reload_loss_difference':reload_loss-selected_loss,'reload_greedy_tokens_equal':True,'greedy_probe_changed':base_tokens['token_ids']!=adapted_tokens['token_ids'],'base_weight_hash_unchanged':unchanged,'peak_metal_gb':mx.get_peak_memory()/1e9,'process_max_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'training_and_validation_seconds':time.monotonic()-train_start,'swap_at_end':system_memory(),'translation_quality_claim':'NOT_EVALUATED; no test generation, COMET or BLEU scores'}
    write_json(rec.root/'outputs/result.json',result)
    write_json(adapter_root/'selection.json',result)
    rec.event('complete',mode=args.mode,steps=len(order),selected_step=best_step,peak_metal_gb=result['peak_metal_gb'])
    rec.finish('complete','technical_pass_not_quality_evaluation',result_file=str(rec.root/'outputs/result.json'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('smoke','train'),required=True)
    parser.add_argument('--run-dir',type=Path,required=True)
    parser.add_argument('--model-dir',type=Path,default=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/'mlx/Qwen3.5-4B-MLX-4bit')
    args = parser.parse_args()
    rec = Recorder(args.run_dir)
    try:
        run(args,rec)
    except BaseException as error:
        (rec.root/'logs/failure.txt').write_text(traceback.format_exc())
        rec.event('failed',error=type(error).__name__,message=str(error))
        rec.finish('interrupted' if isinstance(error,KeyboardInterrupt) else 'failed','not_passed')
        raise


if __name__=='__main__':
    main()
