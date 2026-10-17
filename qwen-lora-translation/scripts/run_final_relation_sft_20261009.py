"""One bounded epoch of unchanged project references; no preference negatives."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='0')
import gc,math,subprocess,shutil,time,traceback
from final_relation_support_20261009 import *
def main():
    check_frozen();c=read(PROTOCOL);run=ROOT/c['run'];assert not run.exists()
    for d in ['inputs','outputs','logs']:(run/d).mkdir(parents=True)
    state=dict(status='running',pid=os.getpid(),started_utc=utc(),formal_updates=0)
    save(run/'run-manifest.json',state)
    for p in [PROTOCOL,QUEUE/'freeze.json',PACKAGE/'tokens.json',PACKAGE/'training-order.json']:
        shutil.copyfile(p,run/'inputs'/p.name)
    import mlx.core as mx
    import mlx.nn as nn
    import mlx.optimizers as optim
    from mlx.utils import tree_flatten,tree_unflatten
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers,save_adapter
    from transformers import AutoTokenizer
    from run_ek2_sft import loss_fn
    from sft_support import serialize_data,system_memory
    from grpo_precision import promote_floating_parameters
    from sft_completion_probe_20261008 import probe as single_probe
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(c['seed'])
    tok=AutoTokenizer.from_pretrained(c['base_model'],local_files_only=True)
    data=serialize_data(PACKAGE,tok,'train_sft');assert data==read(PACKAGE/'tokens.json')
    order=[data[i:i+2] for i in range(0,len(data),2)];assert len(order)==7
    initial=ROOT/c['initializer']
    def native(adapter,step,repeat=False,parent=False):
        tag=('reload_' if repeat else '')+f'valid_step_{step:04}'
        req=run/'inputs'/f'{tag}.json';out=run/'outputs'/f'{tag}.json'
        save(req,dict(arm='sft',step=step,adapter=item(adapter/'adapters.safetensors'),package_valid=item(PACKAGE/'canonical/valid.jsonl'),repeat=repeat,verify_parent=parent),exclusive=True)
        gc.collect();mx.clear_cache()
        with (run/'logs'/f'{tag}.log').open('x') as f:
            subprocess.run([str(MLX),str(ROOT/'scripts/final_relation_native_valid_20261009.py'),'--request',str(req),'--output',str(out)],stdout=f,stderr=subprocess.STDOUT,cwd=ROOT,check=True,env={**os.environ,'MLX_ENABLE_TF32':'1'})
        v=read(out);assert v['status']=='PASS' and len(v['rows'])==200;return v['loss']
    initial_loss=native(initial,0,parent=True)
    model=apply_lora_layers(load_model(Path(c['base_model']),lazy=False,strict=True,trust_remote_code=False),str(initial))
    model.config.lora=read(initial/'adapter_config.json')
    original=mx.load(str(initial/'adapters.safetensors'));flat=dict(tree_flatten(model.trainable_parameters()))
    assert len(flat)==496 and flat.keys()==original.keys()
    assert all(mx.array_equal(v,flat[k]).item() for k,v in original.items())
    assert {int(k.split('.')[3]) for k in flat}==set(range(32))
    policy=promote_floating_parameters(model);save(run/'inputs/precision-policy.json',dict(**policy,MLX_ENABLE_TF32='0'))
    event(run,'initializer_verified',initial_loss=initial_loss,examples=14,updates=7)
    def tensor(row):return mx.array([row['tokens']],dtype=mx.int32)
    def batchloss(model,group):return sum(loss_fn(model,tensor(r),r['prefix']) for r in group)/2
    def raw(group):
        acc=None;records=[]
        for r in group:
            model.train();loss,g=nn.value_and_grad(model,loss_fn)(model,tensor(r),r['prefix']);mx.eval(loss,g)
            f=dict(tree_flatten(g));assert len(f)==496 and all(bool(mx.all(mx.isfinite(x)).item()) for x in f.values())
            acc={k:v.astype(mx.float32)/2 for k,v in f.items()} if acc is None else {k:acc[k]+f[k].astype(mx.float32)/2 for k in acc}
            mx.eval(acc);records.append(dict(segment_id=r['segment_id'],loss=float(loss.item()),chosen_tokens=r['target_tokens']))
            del loss,g,f;gc.collect();mx.clear_cache()
        return tree_unflatten(list(acc.items())),records
    longest=max(data,key=lambda r:len(r['tokens']));shortest=min(data,key=lambda r:len(r['tokens']))
    for label,r in [('short',shortest),('long',longest)]:
        pair=dict(segment_id=r['segment_id'],chosen_tokens=r['tokens'],prefix=r['prefix'],chosen_target_tokens=r['target_tokens'])
        single_probe(model,pair,loss_fn,run/f'outputs/sft-{label}-probe.json',save,item)
    def accumulation_probe(group,label):
        a,records=raw(group);loss,b=nn.value_and_grad(model,batchloss)(model,group);mx.eval(loss,b)
        x,y=dict(tree_flatten(a)),dict(tree_flatten(b));assert x.keys()==y.keys()
        diff={k:float(mx.max(mx.abs(x[k]-y[k])).item()) for k in x}
        norm=sum(float(mx.sum(v*v).item()) for v in x.values());err=sum(float(mx.sum((x[k]-y[k])**2).item()) for k in x)
        rel=math.sqrt(err/max(norm,1e-30));ld=abs(float(loss.item())-sum(v['loss'] for v in records)/2)
        passed=max(diff.values())<=1e-5 and rel<=1e-5 and ld<=1e-4 and norm>0 and math.isfinite(norm)
        if not passed:
            mx.save_safetensors(str(run/f'outputs/{label}-sequential.safetensors'),x);mx.save_safetensors(str(run/f'outputs/{label}-direct.safetensors'),y)
        save(run/f'outputs/{label}.json',dict(status='PASS' if passed else 'FAIL',full_inputs=group,gradient_tensors=496,max_absolute=max(diff.values()),relative_L2=rel,loss_difference=ld,formal_updates=0,differences=diff),exclusive=True)
        assert passed,'Full failure tensors and input retained'
        del a,b,x,y;gc.collect();mx.clear_cache()
    accumulation_probe(order[0],'accumulation-first');accumulation_probe([shortest,longest],'accumulation-short-long')
    def optimizer():return optim.Adam(learning_rate=c['learning_rate'],betas=[.9,.999],eps=1e-8,bias_correction=True)
    def update(opt,group):
        before=int(opt.step.item());t=time.monotonic();g,records=raw(group)
        g,norm=optim.clip_grad_norm(g,1.);mx.eval(g,norm);assert math.isfinite(float(norm.item()))
        opt.update(model,g);mx.eval(model.trainable_parameters(),opt.state)
        assert int(opt.step.item())==before+1
        peak=mx.get_peak_memory()/1024**3
        assert peak<c['observed_stop_GiB'],'Observed memory threshold exceeded; preserve recovery and fail'
        return dict(loss=sum(x['loss'] for x in records)/2,samples=records,gradient_norm_before_clip=float(norm.item()),seconds=time.monotonic()-t,peak_metal_GiB=peak,chosen_tokens=sum(r['target_tokens'] for r in group),clip_calls=1)
    def checkpoint(folder,opt,step):
        assert not folder.exists();save_adapter(model,folder/'adapters.safetensors');mx.save_safetensors(str(folder/'optimizer.safetensors'),dict(tree_flatten(opt.state)))
        assert int(opt.step.item())==step
        return dict(step=step,folder=str(folder.relative_to(ROOT)),files=[item(folder/f) for f in ['adapters.safetensors','adapter_config.json','optimizer.safetensors']])
    opt=optimizer();probe=update(opt,order[0]);expected=dict(tree_flatten(model.trainable_parameters()));expected_opt=dict(tree_flatten(opt.state))
    checkpoint(run/'outputs/technical_probe',opt,1)
    model.load_weights(str(run/'outputs/technical_probe/adapters.safetensors'),strict=False);opt.state=tree_unflatten(list(mx.load(str(run/'outputs/technical_probe/optimizer.safetensors')).items()));mx.eval(model.trainable_parameters(),opt.state)
    assert all(mx.array_equal(v,dict(tree_flatten(model.trainable_parameters()))[k]).item() for k,v in expected.items())
    assert all(mx.array_equal(v,dict(tree_flatten(opt.state))[k]).item() for k,v in expected_opt.items())
    model.load_weights(list(original.items()),strict=False);mx.eval(model.trainable_parameters());opt=optimizer();assert int(opt.step.item())==0
    dest=ROOT/'adapters'/run.name;dest.mkdir(exist_ok=False);last=0;seen=0;elapsed=0
    try:
        for step,group in enumerate(order,1):
            r=update(opt,group);last=step;seen+=r['chosen_tokens'];elapsed+=r['seconds']
            if step==1:
                actual=dict(tree_flatten(model.trainable_parameters()));actual_opt=dict(tree_flatten(opt.state))
                assert all(mx.array_equal(v,actual[k]).item() for k,v in expected.items()) and all(mx.array_equal(v,actual_opt[k]).item() for k,v in expected_opt.items())
                assert r['loss']==probe['loss'] and r['gradient_norm_before_clip']==probe['gradient_norm_before_clip']
                save(run/'outputs/technical-probe-audit.json',dict(status='PASS',all_adapter_and_Adam_tensors_equal=True,adapter_tensors=len(actual),Adam_tensors=len(actual_opt),initializer_reset=True,discarded_probe_updates=1,formal_updates_at_audit=1),exclusive=True)
                del expected,expected_opt,actual,actual_opt
            r.update(step=step,examples_seen=step*2,segment_ids=[v['segment_id'] for v in group],learning_rate=1e-6)
            append(run/'logs/train_steps.jsonl',r);event(run,'training',**r)
        assert seen==c['chosen_tokens_total'] and last==7
        cp=checkpoint(dest/'step-0007',opt,7)
    except BaseException:
        if last and not (dest/f'recovery-{last:04}').exists():checkpoint(dest/f'recovery-{last:04}',opt,last)
        raise
    peak=mx.get_peak_memory()/1024**3
    del model,opt,flat,original;gc.collect();mx.clear_cache()
    final=native(dest/'step-0007',7);again=native(dest/'step-0007',7,repeat=True);assert final==again
    cp['valid_loss']=final
    save(run/'outputs/reload-check.json',dict(status='PASS',full200_validation_loss_difference=again-final),exclusive=True)
    result=dict(status='COMPLETE',steps=7,examples_seen=14,chosen_tokens=seen,optimized_rejected_tokens=0,initial_valid_loss=initial_loss,final_valid_loss=final,checkpoints=[cp],selected_step=7,selection='fixed one pass final',update_seconds=elapsed,peak_metal_GiB=peak,parent_sha256=c['initializer_sha256'],new_API_calls=0,challenge_opened=False,human_gold=False)
    save(run/'outputs/result.json',result,exclusive=True);check_frozen();event(run,'complete',**result)
    state.update(status='complete',formal_updates=7,finished_utc=utc(),files=[item(f) for d in ['inputs','outputs','logs'] for f in sorted((run/d).rglob('*')) if f.is_file()]);save(run/'run-manifest.json',state)
if __name__=='__main__':
    try:main()
    except BaseException:
        run=ROOT/read(PROTOCOL)['run']
        if run.exists():
            (run/'logs/failure.txt').write_text(traceback.format_exc());s=read(run/'run-manifest.json');s.update(status='failed',failure_utc=utc());save(run/'run-manifest.json',s)
        raise
