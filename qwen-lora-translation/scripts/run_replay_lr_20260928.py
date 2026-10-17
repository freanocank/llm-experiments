"""Fixed256-row replay with half LR; training and technical validation only."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='1')
import argparse
import gc
import math
import shutil
import time
import traceback
from importlib import metadata

from replay_lr_support_20260928 import *

def main(arm):
    check_frozen();config=read(PROTOCOL);spec=config['arms'][arm];run=ROOT/spec['run']
    assert not run.exists(),'Never restart or overwrite an existing scientific attempt'
    for d in ['inputs','outputs','logs']:(run/d).mkdir(parents=True)
    state={'status':'running','arm':arm,'started_utc':utc(),'pid':os.getpid(),
           'training_updates':0,'human_review':'NOT_RUN','protocol_sha256':sha(PROTOCOL)}
    save(run/'run-manifest.json',state)
    shutil.copyfile(PROTOCOL,run/'inputs/protocol.json')
    shutil.copyfile(QUEUE/'freeze.json',run/'inputs/freeze.json')
    import mlx.core as mx
    import mlx.nn as nn
    import mlx.optimizers as optim
    from mlx.utils import tree_flatten,tree_unflatten
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers,save_adapter
    from transformers import AutoTokenizer
    from run_ek2_sft import loss_fn,evaluate
    from run_valid_comparison import generate
    from sft_support import serialize_data,system_memory
    mx.set_memory_limit(config['max_metal_memory_GiB']*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    model_dir=Path(config['base_model']);initial=ROOT/config['initializer']
    tokenizer=AutoTokenizer.from_pretrained(str(model_dir),local_files_only=True,trust_remote_code=False)
    train=serialize_data(ROOT/spec['package'],tokenizer,'train_sft')
    valid=serialize_data(ROOT/spec['package'],tokenizer,'valid')
    assert len(train)==256 and sum(r['target_tokens'] for r in train)==spec['supervised_tokens']
    assert all(248046 in r['tokens'][-2:] for r in train),'EOS not supervised'
    save(run/'inputs/training_order.json',{'ids':[r['segment_id'] for r in train],
        'supervised_tokens':sum(r['target_tokens'] for r in train),'all_have_supervised_EOS':True})
    save(run/'inputs/environment.json',{'versions':{n:metadata.version(n) for n in ['mlx','mlx-vlm','transformers','numpy']},
        'MLX_ENABLE_TF32':os.environ['MLX_ENABLE_TF32'],'python':os.sys.executable,'swap':system_memory()})
    model=apply_lora_layers(load_model(model_dir,lazy=False,strict=True,trust_remote_code=False),str(initial))
    model.config.lora=read(initial/'adapter_config.json')
    keys=dict(tree_flatten(model.trainable_parameters()))
    original=mx.load(str(initial/'adapters.safetensors'))
    assert set(keys)==set(original) and all(mx.array_equal(keys[k],v).item() for k,v in original.items())
    assert all(k.endswith(('.lora_a','.lora_b')) for k in keys)
    assert {int(k.split('.')[3]) for k in keys}==set(range(32))
    model.eval()
    historical=read(ROOT/'reports/strong-sft-grpo-low-lr-20260924/comparison.local.json')
    for row,old in zip(valid[:3],historical[:3]):
        out=generate(model,tokenizer,row['tokens'][:row['prefix']],512)
        assert row['segment_id']==old['segment_id'] and out['raw_text'].strip()==old['G'],'Native parent generation drift'
    initial_loss,detail=evaluate(model,valid)
    prior_run=ROOT/spec['original_run']
    assert abs(initial_loss-read(prior_run/'outputs/valid_step_0000.json')['loss'])<=1e-7
    save(run/'outputs/valid_step_0000.json',{'step':0,'loss':initial_loss,'rows':detail})
    event(run,'initializer_verified',arm=arm,valid_loss=initial_loss,steps=256,supervised_tokens=spec['supervised_tokens'],native_generation_exact=True)
    def optimizer():return optim.Adam(learning_rate=config['learning_rate'],betas=[.9,.999],eps=1e-8,bias_correction=True)
    def update(opt,row):
        model.train();t=time.monotonic()
        loss,grads=nn.value_and_grad(model,loss_fn)(model,mx.array([row['tokens']],dtype=mx.int32),row['prefix'])
        grads,norm=optim.clip_grad_norm(grads,1.0);mx.eval(loss,norm,grads)
        l,g=float(loss.item()),float(norm.item());assert math.isfinite(l) and math.isfinite(g)
        opt.update(model,grads);mx.eval(model.trainable_parameters(),opt.state)
        return l,g,time.monotonic()-t
    def checkpoint(folder,opt,step):
        assert not folder.exists();save_adapter(model,folder/'adapters.safetensors')
        mx.save_safetensors(str(folder/'optimizer.safetensors'),dict(tree_flatten(opt.state)))
        assert int(opt.step.item())==step
        return {'step':step,'folder':str(folder.relative_to(ROOT)),
                'files':[item(folder/f) for f in ['adapters.safetensors','optimizer.safetensors','adapter_config.json']]}
    # A reversible update tests the actual gradients, persistence and optimizer.
    opt=optimizer();pl,pg,_=update(opt,train[0])
    expected=dict(tree_flatten(model.trainable_parameters()));expected_opt=dict(tree_flatten(opt.state))
    probe=checkpoint(run/'outputs/technical_probe',opt,1)
    prior_first=read_jsonl(prior_run/'logs/train_steps.jsonl')[0]
    assert pl==prior_first['loss'] and pg==prior_first['gradient_norm_before_clip']
    old_opt=mx.load(str(prior_run/'outputs/technical_probe/optimizer.safetensors'))
    assert set(old_opt)==set(expected_opt)
    lr_fields=[k for k in old_opt if k.endswith('learning_rate')]
    assert len(lr_fields)==1
    assert all(mx.array_equal(old_opt[k],expected_opt[k]).item() for k in old_opt if k not in lr_fields)
    lk=lr_fields[0];assert float(expected_opt[lk].item())==float(old_opt[lk].item())/2
    save(run/'outputs/half-lr-first-update-control.json',{'status':'PASS','first_loss_exact':True,'first_preclip_gradient_norm_exact':True,'all_non_LR_Adam_state_tensors_exact':True,'old_learning_rate':float(old_opt[lk].item()),'new_learning_rate':float(expected_opt[lk].item()),'old_probe_files':[item(prior_run/'outputs/technical_probe/optimizer.safetensors'),item(prior_run/'logs/train_steps.jsonl')]})
    del old_opt
    model.load_weights(str(run/'outputs/technical_probe/adapters.safetensors'),strict=False)
    opt.state=tree_unflatten(list(mx.load(str(run/'outputs/technical_probe/optimizer.safetensors')).items()))
    mx.eval(model.trainable_parameters(),opt.state)
    assert all(mx.array_equal(v,dict(tree_flatten(opt.state))[k]).item() for k,v in expected_opt.items())
    assert all(mx.array_equal(v,dict(tree_flatten(model.trainable_parameters()))[k]).item() for k,v in expected.items())
    model.load_weights(list(original.items()),strict=False);mx.eval(model.trainable_parameters());opt=optimizer()
    assert int(opt.step.item())==0
    destination=ROOT/'adapters'/run.name;destination.mkdir(exist_ok=False)
    elapsed=0.0;tokens=0;last=0;checkpoints=[]
    try:
        for step,row in enumerate(train,1):
            l,g,seconds=update(opt,row);last=step;elapsed+=seconds;tokens+=row['target_tokens']
            if step==1:
                actual=dict(tree_flatten(model.trainable_parameters()));actual_opt=dict(tree_flatten(opt.state))
                assert l==pl and g==pg
                assert all(mx.array_equal(v,actual[k]).item() for k,v in expected.items())
                assert all(mx.array_equal(v,actual_opt[k]).item() for k,v in expected_opt.items())
                save(run/'outputs/technical-probe-audit.json',{'status':'PASS','loss_difference':l-pl,'gradient_difference':g-pg,
                    'all_adapter_and_Adam_tensors_equal':True,'probe_save_reload_equal':True,
                    'discarded_probe_updates':1,'formal_updates_at_audit':1,'initializer_reset':True})
                del expected,expected_opt,actual,actual_opt
            record={'step':step,'segment_id':row['segment_id'],'loss':l,'gradient_norm_before_clip':g,
                    'learning_rate':float(opt.learning_rate.item()),'seconds':seconds,'supervised_tokens':row['target_tokens'],
                    'complete_tokens':len(row['tokens']),'peak_metal_gb':mx.get_peak_memory()/1e9}
            append(run/'logs/train_steps.jsonl',record)
            if step==1 or step%32==0:event(run,'training',**record)
            if step in config['checkpoints']:
                value,details=evaluate(model,valid)
                save(run/f'outputs/valid_step_{step:04}.json',{'step':step,'loss':value,'rows':details})
                cp=checkpoint(destination/f'step-{step:04}',opt,step);cp['valid_loss']=value;checkpoints.append(cp)
                event(run,'validation',step=step,loss=value,swap=system_memory())
        assert tokens==spec['supervised_tokens'] and last==int(opt.step.item())==256
    except BaseException:
        if last and not (destination/f'recovery-{last:04}').exists():checkpoint(destination/f'recovery-{last:04}',opt,last)
        raise
    endpoint=destination/'step-0256';before=checkpoints[-1]['valid_loss']
    del model,opt,keys,original;gc.collect();mx.clear_cache()
    model=apply_lora_layers(load_model(model_dir,lazy=False,strict=True,trust_remote_code=False),str(endpoint));model.eval()
    after,details=evaluate(model,valid);assert abs(after-before)<=1e-7
    save(run/'outputs/reload-check.json',{'status':'PASS','full200_validation_loss_difference':after-before,'fresh_model':True})
    event(run,'training_complete',steps=last,supervised_tokens=tokens,validation_loss=after)
    check_frozen()
    result={'status':'COMPLETE','arm':arm,'steps':last,'supervised_tokens':tokens,'initial_valid_loss':initial_loss,
            'final_valid_loss':after,'checkpoints':checkpoints,'selected_step':256,'selection':'fixed final',
            'update_seconds':elapsed,'peak_metal_gb':mx.get_peak_memory()/1e9,'new_API_calls':0,
            'parent_sha256':config['initializer_sha256'],'base_hash_unchanged':True,
            'test_use':'exposed regression only; no selection','challenge_opened':False}
    save(run/'outputs/result.json',result)
    event(run,'complete',arm=arm)
    state.update(status='complete',finished_utc=utc(),training_updates=last,
                 files=[item(f) for d in ['inputs','outputs','logs'] for f in sorted((run/d).rglob('*')) if f.is_file()])
    save(run/'run-manifest.json',state)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--arm',choices=['random_matched','targeted'],required=True);args=p.parse_args()
    try:main(args.arm)
    except BaseException:
        error=traceback.format_exc();run=ROOT/read(PROTOCOL)['arms'][args.arm]['run']
        if run.exists():
            (run/'logs/failure.txt').write_text(error)
            manifest=read(run/'run-manifest.json');manifest.update(status='failed',failure_utc=utc());save(run/'run-manifest.json',manifest)
        raise
