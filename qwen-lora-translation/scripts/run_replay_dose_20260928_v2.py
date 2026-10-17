"""Reconstruct missing 64-step checkpoints, prove exact 128-step replay, and decode."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='1')
from pathlib import Path
import argparse
import gc
import math
import shutil
import time
import traceback
from importlib import metadata
from replay_dose_support_20260928_v2 import *

def reconstruct(arm):
    check_frozen();cfg=read(PROTOCOL);spec=cfg['arms'][arm]
    run=ROOT/spec['reconstruction_run'];assert not run.exists()
    for d in ['inputs','outputs','logs']:(run/d).mkdir(parents=True)
    state={'status':'running','arm':arm,'pid':os.getpid(),'started_utc':utc(),'training_updates':0,'purpose':'RECOVER_64_AND_VERIFY_EXACT_ORIGINAL_128'}
    save(run/'run-manifest.json',state)
    shutil.copyfile(PROTOCOL,run/'inputs/protocol.json');shutil.copyfile(QUEUE/'freeze.json',run/'inputs/freeze.json')
    import mlx.core as mx
    import mlx.nn as nn
    import mlx.optimizers as optim
    from mlx.utils import tree_flatten,tree_unflatten
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers,save_adapter
    from transformers import AutoTokenizer
    from run_ek2_sft import loss_fn,evaluate
    from sft_support import serialize_data,system_memory
    from run_valid_comparison import generate
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    tok=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
    train=serialize_data(ROOT/spec['package'],tok,'train_sft')[:128]
    valid=serialize_data(ROOT/spec['package'],tok,'valid')
    oldrun=ROOT/spec['original_run'];oldsteps=read_jsonl(oldrun/'logs/train_steps.jsonl')[:128]
    assert len(train)==len(oldsteps)==128 and len(valid)==200
    assert [r['segment_id'] for r in train]==[r['segment_id'] for r in oldsteps]
    assert all(248046 in r['tokens'][-2:] and len(r['tokens'])<=1024 for r in train)
    save(run/'inputs/training_order.json',{'ids':[r['segment_id'] for r in train], 'supervised_tokens':sum(r['target_tokens'] for r in train)})
    save(run/'inputs/environment.json',{'versions':{n:metadata.version(n) for n in ['mlx','mlx-vlm','transformers','numpy']},'MLX_ENABLE_TF32':os.environ['MLX_ENABLE_TF32'],'python':os.sys.executable,'memory':system_memory()})
    initial=ROOT/cfg['initializer'];model=apply_lora_layers(load_model(Path(cfg['base_model']),lazy=False,strict=True,trust_remote_code=False),str(initial))
    model.config.lora=read(initial/'adapter_config.json')
    original=mx.load(str(initial/'adapters.safetensors'));actual=dict(tree_flatten(model.trainable_parameters()))
    assert set(actual)==set(original) and all(mx.array_equal(v,actual[k]).item() for k,v in original.items())
    assert all(k.endswith(('.lora_a','.lora_b')) for k in actual)
    assert {int(k.split('.')[3]) for k in actual}==set(range(32))
    del actual
    # Repeat the original initial checks and reversible probe before reconstruction.
    model.eval();historic=read(ROOT/'reports/strong-sft-grpo-low-lr-20260924/comparison.local.json')
    for r,o in zip(valid[:3],historic[:3]):assert generate(model,tok,r['tokens'][:r['prefix']],512)['raw_text'].strip()==o['G']
    loss0,details=evaluate(model,valid);old0=read(oldrun/'outputs/valid_step_0000.json')
    assert loss0==old0['loss']
    save(run/'outputs/valid_step_0000.json',{'step':0,'loss':loss0,'rows':details})
    def optimizer():return optim.Adam(learning_rate=cfg['learning_rate'],betas=[.9,.999],eps=1e-8,bias_correction=True)
    def update(opt,row):
        model.train();start=time.monotonic()
        loss,grads=nn.value_and_grad(model,loss_fn)(model,mx.array([row['tokens']],dtype=mx.int32),row['prefix'])
        grads,norm=optim.clip_grad_norm(grads,1.0);mx.eval(loss,norm,grads)
        l,g=float(loss.item()),float(norm.item());assert math.isfinite(l) and math.isfinite(g)
        opt.update(model,grads);mx.eval(model.trainable_parameters(),opt.state)
        return l,g,time.monotonic()-start
    def checkpoint(folder,opt,step):
        assert not folder.exists();save_adapter(model,folder/'adapters.safetensors')
        mx.save_safetensors(str(folder/'optimizer.safetensors'),dict(tree_flatten(opt.state)))
        assert int(opt.step.item())==step
        return {'step':step,'folder':str(folder.relative_to(ROOT)),'files':[item(folder/f) for f in ['adapters.safetensors','optimizer.safetensors','adapter_config.json']]}
    opt=optimizer();pl,pg,_=update(opt,train[0]);expected=dict(tree_flatten(model.trainable_parameters()));expectedopt=dict(tree_flatten(opt.state))
    checkpoint(run/'outputs/technical_probe',opt,1)
    model.load_weights(str(run/'outputs/technical_probe/adapters.safetensors'),strict=False)
    opt.state=tree_unflatten(list(mx.load(str(run/'outputs/technical_probe/optimizer.safetensors')).items()))
    mx.eval(model.trainable_parameters(),opt.state)
    assert all(mx.array_equal(v,dict(tree_flatten(model.trainable_parameters()))[k]).item() for k,v in expected.items())
    assert all(mx.array_equal(v,dict(tree_flatten(opt.state))[k]).item() for k,v in expectedopt.items())
    model.load_weights(list(original.items()),strict=False);mx.eval(model.trainable_parameters());opt=optimizer()
    destination=ROOT/'adapters'/run.name;destination.mkdir(exist_ok=False);last=0;tokens=0;checkpoints=[]
    try:
        for step,(row,old) in enumerate(zip(train,oldsteps),1):
            l,g,seconds=update(opt,row);last=step;tokens+=row['target_tokens']
            record={'step':step,'segment_id':row['segment_id'],'loss':l,'gradient_norm_before_clip':g,
                    'loss_difference_vs_original':l-old['loss'],'gradient_difference_vs_original':g-old['gradient_norm_before_clip'],
                    'seconds':seconds,'learning_rate':float(opt.learning_rate.item()),'supervised_tokens':row['target_tokens'],
                    'complete_tokens':len(row['tokens']),'peak_metal_gb':mx.get_peak_memory()/1e9}
            append(run/'logs/train_steps.jsonl',record)
            assert l==old['loss'] and g==old['gradient_norm_before_clip'],'Reconstruction drift: preserve failure; never label as same trajectory'
            if step==1:
                assert l==pl and g==pg
                assert all(mx.array_equal(v,dict(tree_flatten(model.trainable_parameters()))[k]).item() for k,v in expected.items())
                assert all(mx.array_equal(v,dict(tree_flatten(opt.state))[k]).item() for k,v in expectedopt.items())
                del expected,expectedopt
            if step%32==0:event(run,'reconstruct',**record)
            if step in [64,128]:
                val,detail=evaluate(model,valid)
                save(run/f'outputs/valid_step_{step:04}.json',{'step':step,'loss':val,'rows':detail})
                cp=checkpoint(destination/f'step-{step:04}',opt,step);cp['valid_loss']=val;checkpoints.append(cp)
        oldcheckpoint=endpoint_path(arm,128)
        equality={}
        for filename in ['adapters.safetensors','optimizer.safetensors']:
            a=mx.load(str(destination/'step-0128'/filename));b=mx.load(str(oldcheckpoint/filename))
            assert set(a)==set(b)
            diff={k:float(mx.max(mx.abs(a[k].astype(mx.float32)-b[k].astype(mx.float32))).item()) for k in a}
            assert all(mx.array_equal(a[k],b[k]).item() for k in a)
            equality[filename]={'tensor_count':len(a),'max_absolute_difference':max(diff.values()),'all_tensors_exact':True}
        assert checkpoints[-1]['valid_loss']==read(oldrun/'outputs/valid_step_0128.json')['loss']
        save(run/'outputs/trajectory-audit.json',{'status':'PASS','loss_and_gradient_steps_exact':128,'tensors':equality,'initial_loss_exact':True,'midpoint_loss_exact':True,'frozen128_used_for_evaluation':True})
        del model,opt,original,a,b;gc.collect();mx.clear_cache()
        model=apply_lora_layers(load_model(Path(cfg['base_model']),lazy=False,strict=True,trust_remote_code=False),str(destination/'step-0064'));model.eval()
        loss64,details=evaluate(model,valid);assert abs(loss64-checkpoints[0]['valid_loss'])<=1e-7
        save(run/'outputs/reload-check.json',{'status':'PASS','full200_loss_difference':loss64-checkpoints[0]['valid_loss'],'step':64})
        check_frozen()
        save(run/'outputs/result.json',{'status':'COMPLETE','reconstruction_updates':128,'supervised_tokens':tokens,
            'evaluated_new_doses':[64,128],'checkpoints':checkpoints,'exact_original_trajectory':True,'peak_metal_gb':mx.get_peak_memory()/1e9})
        event(run,'complete',arm=arm)
        state.update(status='complete',training_updates=128,finished_utc=utc(),files=[item(f) for d in ['inputs','outputs','logs'] for f in sorted((run/d).rglob('*')) if f.is_file()])
        save(run/'run-manifest.json',state)
    except BaseException:
        if last and not (destination/f'recovery-{last:04}').exists() and 'opt' in locals():checkpoint(destination/f'recovery-{last:04}',opt,last)
        (run/'logs/failure.txt').write_text(traceback.format_exc());state.update(status='failed',training_updates=last);save(run/'run-manifest.json',state);raise

def decode(arm,step,split):
    check_frozen();cfg=read(PROTOCOL);run=ROOT/cfg['generation_run']
    for d in ['inputs','outputs','logs']:(run/d).mkdir(parents=True,exist_ok=True)
    recon=ROOT/cfg['arms'][arm]['reconstruction_run'];assert read(recon/'run-manifest.json')['status']=='complete'
    verify(read(recon/'run-manifest.json')['files']);assert read(recon/'outputs/trajectory-audit.json')['status']=='PASS'
    for cp in read(recon/'outputs/result.json')['checkpoints']:verify(cp['files'])
    if split=='regression300':
        decision=read(REPORT/'dev-selection.json');assert decision['status']=='FROZEN_BEFORE_NEW_REGRESSION_OUTPUTS'
        verify(read(REPORT/'dev200.analysis-manifest.json')['files'])
    import mlx.core as mx
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    from transformers import AutoTokenizer
    from sft_support import serialize_data
    from run_valid_comparison import generate
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    tok=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
    if split=='dev200':
        valid=serialize_data(ROOT/cfg['arms'][arm]['package'],tok,'valid')
        prompts=[{'segment_id':r['segment_id'],'group_id':r['group_id'],'tokens':r['tokens'][:r['prefix']]} for r in valid]
    else:prompts=read_jsonl(ROOT/cfg['regression_prompts'])
    source=read(OLD_REPORT/f'{split}.comparison.json')
    assert [(x['segment_id'],x['group_id']) for x in prompts]==[(x['segment_id'],x['group_id']) for x in source]
    checkpoint=endpoint_path(arm,step)
    model=apply_lora_layers(load_model(Path(cfg['base_model']),lazy=False,strict=True,trust_remote_code=False),str(checkpoint));model.eval()
    output=generation_path(arm,step,split);assert not output.exists()
    save(run/f'inputs/{split}__{arm}_{step:03}.json',{'protocol':item(PROTOCOL),'adapter':item(checkpoint/'adapters.safetensors'),
         'source_rows':item(OLD_REPORT/f'{split}.comparison.json'),'prompts_sha256':__import__('hashlib').sha256(__import__('json').dumps(prompts,sort_keys=True).encode()).hexdigest(),'count':len(prompts)},exclusive=True)
    for i,row in enumerate(prompts,1):
        result=generate(model,tok,row['tokens'],512)
        append(output,{'arm':arm,'step':step,'index':i,'segment_id':row['segment_id'],'group_id':row['group_id'],**result})
        if i%50==0:event(run,'generation',arm=arm,step=step,split=split,done=i,total=len(prompts))
    check_frozen()
    save(output.with_suffix('.complete.json'),{'status':'PASS','rows':len(prompts),'files':[item(output),item(run/f'inputs/{split}__{arm}_{step:03}.json')],'completed_utc':utc()},exclusive=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['reconstruct','decode']);p.add_argument('--arm',choices=['random_matched','targeted'],required=True)
    p.add_argument('--step',type=int,choices=[64,128]);p.add_argument('--split',choices=['dev200','regression300']);a=p.parse_args()
    if a.phase=='reconstruct':reconstruct(a.arm)
    else:decode(a.arm,a.step,a.split)
