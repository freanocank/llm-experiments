#!/usr/bin/env python3
"""Matched pure-SFT epoch comparison, reconstructing original Adam state first."""
import argparse
import gc
import json
import math
import os
from pathlib import Path
import shutil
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
from mlx_vlm.trainer.utils import save_adapter,apply_lora_layers
from sft_support import Recorder,read_jsonl,serialize_data,sha,write_json,system_memory
from run_ek2_sft import attach_adapter,training_mode,loss_fn,evaluate,greedy_probe
from run_valid_comparison import generate
from grpo_client import RewardClient
from corpus_rules import syntax_flags


def append(path,value):
    with path.open('a') as stream:stream.write(json.dumps(value,ensure_ascii=False,allow_nan=False)+'\n')


def run(args,rec):
    root=Path(__file__).resolve().parents[1]
    config=json.loads((root/'configs/sft_epochs_20260922.json').read_text())
    package=root/'data/prepared/ek2-real-v0.1'
    data_manifest=json.loads((package/'manifest.json').read_text())
    for item in data_manifest['files']:
        if sha(package/item['path'])!=item['sha256']:raise ValueError('Dataset changed')
    if sha(args.model_dir/'model.safetensors')!=config['base_sha256']:raise ValueError('Base changed')
    rec.freeze_code_and_environment(config)
    for name in ('run_sft_epochs.py','run_valid_comparison.py','grpo_client.py','grpo_reward_worker.py','grpo_rewards.py','corpus_rules.py'):
        shutil.copyfile(root/'scripts'/name,rec.root/'inputs'/name)
    shutil.copyfile(root/'configs/sft_epochs_20260922.json',rec.root/'inputs/frozen_protocol.json')
    shutil.copyfile(root/'env/evaluation-20260922.lock.txt',rec.root/'inputs/evaluation.lock.txt')
    rec.manifest['model'].update(id=config['model'],revision=config['revision'],tokenizer_id=config['model'],tokenizer_revision=config['revision'],dtype='same original MLX affine 4-bit; LoRA float32',device='Apple Metal GPU')
    rec.manifest['command']=f'{os.sys.executable} scripts/run_sft_epochs.py --run-dir {args.run_dir}'
    rec.save();mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    tokenizer=AutoTokenizer.from_pretrained(str(args.model_dir),local_files_only=True,trust_remote_code=False)
    train=serialize_data(package,tokenizer,'train_sft');valid=serialize_data(package,tokenizer,'valid')
    canonical=read_jsonl(package/'canonical/valid.jsonl')
    rng=np.random.default_rng(42);orders=[rng.permutation(len(train)).tolist() for _ in range(4)]
    original_order=json.loads((root/'runs/2026-09-22_sft_01/inputs/training_order.json').read_text())['ids']
    if [train[i]['segment_id'] for i in orders[0]]!=original_order:raise ValueError('Epoch-1 order differs')
    write_json(rec.root/'inputs/training_orders.json',{'epochs':[[train[i]['segment_id'] for i in order] for order in orders]})
    original=json.loads((root/'runs/2026-09-22_sft_01/outputs/result.json').read_text())
    original_step1=read_jsonl(root/'runs/2026-09-22_sft_01/logs/train_steps.jsonl')[0]
    model=load_model(args.model_dir,lazy=False,strict=True,trust_remote_code=False)
    probe=min(train,key=lambda r:abs(len(r['tokens'])-150))
    # Match the original pre-LoRA forward calls and initialization order.
    model.eval();base_probe_loss=float(loss_fn(model,mx.array([probe['tokens']],dtype=mx.int32),probe['prefix']).item())
    greedy_probe(model,tokenizer,probe)
    info=attach_adapter(model);write_json(rec.root/'inputs/adapter_modules.json',info)
    model.eval();float(loss_fn(model,mx.array([probe['tokens']],dtype=mx.int32),probe['prefix']).item())
    baseline,detail=evaluate(model,valid)
    write_json(rec.root/'outputs/valid_step_0000.json',{'loss':baseline,'rows':detail})
    if abs(baseline-original['baseline_valid_loss'])>1e-7:raise ValueError('Original baseline loss not reproduced')
    optimizer=optim.Adam(learning_rate=1e-5,betas=[.9,.999],eps=1e-8,bias_correction=True)
    vg=nn.value_and_grad(model,loss_fn)
    destination=root/'adapters'/rec.manifest['run_id'];destination.mkdir(exist_ok=False)
    results=[];client=None;global_start=time.monotonic();cumulative_training=0.0
    rec.event('replay_started',baseline_valid_loss=baseline,base_probe_loss=base_probe_loss,epochs=4,steps_per_epoch=1006,swap=system_memory())
    try:
        for epoch,order in enumerate(orders,1):
            epoch_start=time.monotonic();epoch_training=0.0;weighted_loss=0.0;token_count=0
            for within,index in enumerate(order,1):
                step=(epoch-1)*1006+within;row=train[index];training_mode(model);t0=time.monotonic()
                x=mx.array([row['tokens']],dtype=mx.int32)
                loss,grads=vg(model,x,row['prefix']);grads,norm=optim.clip_grad_norm(grads,1.0);mx.eval(loss,norm,grads)
                scalar,n=float(loss.item()),float(norm.item())
                if not math.isfinite(scalar) or not math.isfinite(n):raise ValueError('Nonfinite SFT update')
                if step==1 and (abs(scalar-original_step1['loss'])>1e-7 or abs(n-original_step1['gradient_norm_before_clip'])>1e-5):
                    raise ValueError('First replay update differs from original')
                optimizer.update(model,grads);mx.eval(model.trainable_parameters(),optimizer.state)
                seconds=time.monotonic()-t0;epoch_training+=seconds;cumulative_training+=seconds
                weighted_loss+=scalar*row['target_tokens'];token_count+=row['target_tokens']
                record={'epoch':epoch,'step_in_epoch':within,'step':step,'segment_id':row['segment_id'],'loss':scalar,'gradient_norm_before_clip':n,'seconds':seconds,'complete_tokens':len(row['tokens']),'supervised_tokens':row['target_tokens'],'peak_metal_gb':mx.get_peak_memory()/1e9,'active_metal_gb':mx.get_active_memory()/1e9}
                append(rec.root/'logs/train_steps.jsonl',record)
                if within==1 or within%50==0 or within==1006:rec.event('training',**record,elapsed_seconds=time.monotonic()-global_start)
                del x,loss,grads,norm
                if epoch==1 and within in (250,500,750,1000):
                    value,detail=evaluate(model,valid)
                    write_json(rec.root/f'outputs/valid_step_{step:04d}.json',{'loss':value,'rows':detail})
                    expected=next(c['loss'] for c in original['checkpoints'] if c['step']==within)
                    if abs(value-expected)>1e-7:raise ValueError(f'Replay validation diverges at {step}')
                    rec.event('replay_validation',step=step,loss=value,difference=value-expected)
            value,detail=evaluate(model,valid)
            write_json(rec.root/f'outputs/valid_step_{step:04d}.json',{'loss':value,'rows':detail})
            checkpoint=destination/f'epoch-{epoch:02d}-step-{step:04d}'
            save_adapter(model,checkpoint/'adapters.safetensors')
            mx.save_safetensors(str(checkpoint/'optimizer.safetensors'),dict(tree_flatten(optimizer.state)))
            if epoch==1:
                before=mx.load(str(root/config['reference_one_epoch_adapter']/'adapters.safetensors'))
                after=mx.load(str(checkpoint/'adapters.safetensors'))
                equal=set(before)==set(after) and all(bool(mx.array_equal(before[k],after[k]).item()) for k in before)
                if not equal:raise ValueError('Epoch-1 adapter tensor replay differs; do not continue with a confounded baseline')
                write_json(rec.root/'outputs/replay_equality.json',{'all_adapter_tensors_exactly_equal':True,'tensors':len(before),'original_sha256':config['reference_one_epoch_sha256'],'replay_sha256':sha(checkpoint/'adapters.safetensors'),'optimizer_reconstructed_by_replay':True})
                del before,after
                summary=json.loads((root/'reports/validation-2026-09-22-v2/summary.json').read_text())
                metrics={k:summary['metrics'][k]['sft'] for k in ('COMET','BLEU','chrF')}
                shutil.copyfile(root/'runs/2026-09-22_valid_ab_01/outputs/sft.local.jsonl',rec.root/'outputs/epoch_01_translations.local.jsonl')
                metrics.update(translation_origin='exact-adapter-matched original B outputs',format_risk_records=10,caps=0,empty=0)
                rec.event('epoch1_replay_verified',adapter_tensors_exactly_equal=True)
            else:
                model.eval();outputs=[]
                for i,(row,reference) in enumerate(zip(valid,canonical),1):
                    output={'segment_id':row['segment_id'],'group_id':row['group_id'],**generate(model,tokenizer,row['tokens'][:row['prefix']],512)}
                    output['format_risk_flags']=syntax_flags(reference['source'],output['raw_text'].strip())
                    outputs.append(output)
                    if i%50==0:rec.event('validation_generation',epoch=epoch,done=i,total=200)
                if client is None:client=RewardClient(root,rec.root/'logs/comet_worker.log','mps')
                scored=client.request(op='score',lexical_metrics=True,samples=[{'src':r['source'],'ref':r['target'],'mt':o['raw_text'].strip()} for r,o in zip(canonical,outputs)])
                for output,score in zip(outputs,scored['scores']):output['COMET']=score
                for output in outputs:append(rec.root/f'outputs/epoch_{epoch:02d}_translations.local.jsonl',output)
                metrics={'COMET':float(np.mean(scored['scores'])),'BLEU':scored['BLEU'],'chrF':scored['chrF'],
                    'format_risk_records':sum(bool(o['format_risk_flags']) for o in outputs),'caps':sum(o['stop_reason']=='max_tokens' for o in outputs),'empty':sum(not o['raw_text'].strip() for o in outputs)}
            record={'epoch':epoch,'step':step,'training_token_weighted_loss':weighted_loss/token_count,
                'valid_loss':value,**metrics,'epoch_training_seconds':epoch_training,
                'cumulative_training_seconds':cumulative_training,'epoch_wall_seconds':time.monotonic()-epoch_start,
                'peak_metal_gb':mx.get_peak_memory()/1e9,'adapter':str(checkpoint.relative_to(root)),'adapter_sha256':sha(checkpoint/'adapters.safetensors')}
            results.append(record);append(rec.root/'outputs/epoch_results.jsonl',record);rec.event('epoch_complete',**record)
    finally:
        if client is not None:client.close()
    selected=min(results,key=lambda r:(r['valid_loss'],r['epoch']))
    model.load_weights(str(root/selected['adapter']/'adapters.safetensors'),strict=False);model.eval()
    loss_before=float(loss_fn(model,mx.array([probe['tokens']],dtype=mx.int32),probe['prefix']).item())
    token_before=greedy_probe(model,tokenizer,probe)
    del model,optimizer,vg;gc.collect();mx.clear_cache()
    model=apply_lora_layers(load_model(args.model_dir,lazy=False,strict=True,trust_remote_code=False),str(root/selected['adapter']));model.eval()
    loss_after=float(loss_fn(model,mx.array([probe['tokens']],dtype=mx.int32),probe['prefix']).item());token_after=greedy_probe(model,tokenizer,probe)
    if abs(loss_before-loss_after)>1e-5 or token_before['token_ids']!=token_after['token_ids']:raise ValueError('Reload differs')
    if sha(args.model_dir/'model.safetensors')!=config['base_sha256']:raise ValueError('Base file changed')
    result={'status':'PASS','epochs':results,'selected_epoch':selected['epoch'],'selected_adapter':selected['adapter'],
        'selection':'lowest validation loss at epoch end','replay_adapter_exactly_equal':True,'reload_greedy_equal':True,
        'reload_loss_difference':loss_after-loss_before,'base_weight_unchanged':True,'test_generation':'NOT_RUN',
        'existing_B_and_GRPO_initialization_unchanged':True,'total_steps':4024,'total_training_validation_seconds':time.monotonic()-global_start}
    write_json(rec.root/'outputs/result.json',result);write_json(destination/'selection.json',result)
    rec.event('complete',selected_epoch=selected['epoch'],steps=4024)
    rec.finish('complete','MATCHED_SFT_EPOCH_COMPARISON_COMPLETE_VALIDATION_ONLY')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir',required=True,type=Path)
    parser.add_argument('--model-dir',type=Path,default=Path(os.environ.get('LOCAL_MODEL_ROOT',Path.home()/'Models'))/'mlx/Qwen3.5-4B-MLX-4bit')
    args=parser.parse_args();rec=Recorder(args.run_dir)
    try:run(args,rec)
    except BaseException as error:
        (rec.root/'logs/failure.txt').write_text(traceback.format_exc());rec.event('failed',error=type(error).__name__,message=str(error));rec.finish('failed','NOT_PASSED');raise


if __name__=='__main__':main()
