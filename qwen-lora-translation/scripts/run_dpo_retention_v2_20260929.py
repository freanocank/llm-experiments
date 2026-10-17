"""DPO control replay versus DPO plus chosen completion cross entropy."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false', MLX_ENABLE_TF32='0')
import argparse
import gc
import math
import shutil
import subprocess
import time
import traceback
from importlib import metadata

from retention_support_v2_20260929 import *

def main(arm):
    check_frozen(); cfg = read(PROTOCOL); spec = cfg['arms'][arm]; run = ROOT / spec['run']
    assert not run.exists(), 'Never overwrite a started scientific attempt'
    for d in ['inputs','outputs','logs']:(run / d).mkdir(parents=True)
    state = {'status':'running', 'arm':arm, 'started_utc':utc(), 'pid':os.getpid(), 'training_updates':0,
             'human_review':'NOT_RUN', 'protocol_sha256':sha(PROTOCOL)}
    save(run / 'run-manifest.json', state)
    for source, dest in [(PROTOCOL,'protocol.json'),(QUEUE/'freeze.json','freeze.json')]:
        shutil.copyfile(source, run/'inputs'/dest)
    import mlx.core as mx
    import mlx.nn as nn
    import mlx.optimizers as optim
    from mlx.utils import tree_flatten, tree_unflatten
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers, save_adapter
    from transformers import AutoTokenizer
    from run_ek2_sft import loss_fn, evaluate
    from run_valid_comparison import generate
    from sft_support import serialize_data, system_memory
    mx.set_memory_limit(cfg['max_metal_memory_GiB']*1024**3); mx.set_cache_limit(1024**3); mx.random.seed(cfg['seed'])
    model_dir = Path(cfg['base_model']); initial = ROOT / cfg['initializer']
    assert sha(initial/'adapters.safetensors') == cfg['initializer_sha256']
    tok = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True, trust_remote_code=False)
    package = ROOT / spec['package']; data = serialize_data(package, tok, 'train_sft')
    valid = serialize_data(package, tok, 'valid'); pairs = read(package/'preference-pairs.json')
    assert len(pairs) == len(data) == spec['pairs'] == 27
    for p, r in zip(pairs, data):
        assert p['segment_id'] == r['segment_id'] and p['chosen_tokens'] == r['tokens'] and p['prefix'] == r['prefix']
        assert p['chosen_target_tokens'] == r['target_tokens']
        assert p['chosen_tokens'][:p['prefix']] == p['rejected_tokens'][:p['prefix']]
    order = pairs * cfg['passes']; assert len(order) == cfg['steps']
    save(run/'inputs/training_order.json', {'ids':[p['segment_id'] for p in order], 'chosen_tokens':spec['chosen_tokens_total'],
         'rejected_tokens_in_DPO':spec['rejected_tokens_total'], 'same_chosen_data_and_order_both_arms':True})
    save(run/'inputs/environment.json', {'versions':{n:metadata.version(n) for n in ['mlx','mlx-vlm','transformers','numpy']},
         'MLX_ENABLE_TF32':'0', 'training_floating_dtype':'float32', 'python':os.sys.executable, 'swap':system_memory()})
    def native_validation(checkpoint, step, *, repeat=False, verify_parent=False):
        tag=('reload_' if repeat else '')+f'valid_step_{step:04}'
        request=run/'inputs'/f'{tag}.json'; output=run/'outputs'/f'{tag}.json'
        save(request,{'arm':arm,'step':step,'adapter':item(checkpoint/'adapters.safetensors'),
            'package_valid':item(package/'canonical/valid.jsonl'),'repeat':repeat,'verify_parent':verify_parent},exclusive=True)
        gc.collect();mx.clear_cache()
        with (run/'logs'/f'{tag}.log').open('x') as log:
            subprocess.run([os.sys.executable,str(ROOT/'scripts/retention_native_valid_v2_20260929.py'),
                '--request',str(request),'--output',str(output)],env={**os.environ,'MLX_ENABLE_TF32':'1'},
                stdout=log,stderr=subprocess.STDOUT,check=True,cwd=ROOT)
        result=read(output);assert result['status']=='PASS' and len(result['rows'])==200 and result['MLX_ENABLE_TF32']=='1'
        return result['loss'],result['rows']
    initial_loss,detail=native_validation(initial,0,verify_parent=True)
    model = apply_lora_layers(load_model(model_dir, lazy=False, strict=True, trust_remote_code=False), str(initial))
    model.config.lora = read(initial/'adapter_config.json')
    keys = dict(tree_flatten(model.trainable_parameters())); original = mx.load(str(initial/'adapters.safetensors'))
    assert set(keys) == set(original) and all(mx.array_equal(keys[k],v).item() for k,v in original.items())
    assert all(k.endswith(('.lora_a','.lora_b')) for k in keys)
    assert {int(k.split('.')[3]) for k in keys} == set(range(32))
    from grpo_precision import promote_floating_parameters
    precision=promote_floating_parameters(model)
    save(run/'inputs/precision-policy.json',{**precision,'MLX_ENABLE_TF32':'0','reference_mode':'train differentiable',
         'validation':'separate native TF32=1 process; original deployment dtypes; packed4bit unchanged'})
    event(run,'initializer_verified',arm=arm,valid_loss=initial_loss,pairs=27,steps=cfg['steps'],native_generation_exact=True)

    def sequence_logp(model, tokens, prefix):
        # logits at prefix-1 predict the first answer token; never score prompt labels.
        logits = model.language_model(tokens[:,:-1]).logits[:,prefix-1:,:].astype(mx.float32)
        return -mx.sum(nn.losses.cross_entropy(logits, tokens[:,prefix:], reduction='none'))

    def tensor(ids):return mx.array([ids], dtype=mx.int32)

    def pair_logps(pair):
        model.train()
        c = sequence_logp(model, tensor(pair['chosen_tokens']), pair['prefix'])
        r = sequence_logp(model, tensor(pair['rejected_tokens']), pair['prefix'])
        mx.eval(c,r)
        values = (float(c.item()), float(r.item()))
        assert all(math.isfinite(x) for x in values)
        return values

    reference = []
    for p in pairs:
        c,r = pair_logps(p)
        reference.append({'segment_id':p['segment_id'],'chosen_logp':c,'rejected_logp':r,
                          'chosen_tokens':p['chosen_target_tokens'],'rejected_tokens':p['rejected_target_tokens']})
    refpath = run/'inputs/reference-logps.json'
    save(refpath, {'status':'FIXED_BEFORE_ANY_UPDATE','parent':item(initial/'adapters.safetensors'),
                  'pairs':item(package/'preference-pairs.json'),'rows':reference,'sequence_reduction':'sum'}, exclusive=True)
    assert read(refpath) == read(ROOT/cfg['cached_control_run']/'inputs/reference-logps.json'), 'Reference path drift'
    refhash = sha(refpath); ref = {r['segment_id']:r for r in reference}
    beta = cfg['DPO_beta']; alpha = spec['chosen_NLL_alpha']

    def dpo_loss(model, chosen, rejected, prefix, ref_c, ref_r):
        margin = beta * ((sequence_logp(model,chosen,prefix)-sequence_logp(model,rejected,prefix))-(ref_c-ref_r))
        return mx.logaddexp(mx.array(0., dtype=mx.float32), -margin)

    def ce_only(m,c,r,p,rc,rr):return loss_fn(m,c,p)

    def objective_gradient(model,chosen,rejected,prefix,ref_c,ref_r):
        # FP32 explicit gradient accumulation: preserve component arithmetic.
        dl,dg=nn.value_and_grad(model,dpo_loss)(model,chosen,rejected,prefix,ref_c,ref_r)
        mx.eval(dl,dg)
        if alpha==0:return dl,dg
        ce,cg=nn.value_and_grad(model,ce_only)(model,chosen,rejected,prefix,ref_c,ref_r)
        mx.eval(ce,cg)
        dflat,cflat=dict(tree_flatten(dg)),dict(tree_flatten(cg))
        return dl+alpha*ce,tree_unflatten([(k,dflat[k]+alpha*cflat[k]) for k in dflat])

    def linear_parent_gradient(model, chosen, rejected, prefix):
        return beta/2 * (-sequence_logp(model,chosen,prefix)+sequence_logp(model,rejected,prefix))

    # The standard DPO derivative at theta=reference equals beta/2 times (chosen CE sum - rejected CE sum).
    p = pairs[0]; c,r = tensor(p['chosen_tokens']),tensor(p['rejected_tokens']); rr = ref[p['segment_id']]
    model.train()
    dloss,dgrad = nn.value_and_grad(model,dpo_loss)(model,c,r,p['prefix'],mx.array(rr['chosen_logp']),mx.array(rr['rejected_logp']))
    _,identity_grad = nn.value_and_grad(model,linear_parent_gradient)(model,c,r,p['prefix'])
    ce = loss_fn(model,c,p['prefix']); lp = sequence_logp(model,c,p['prefix'])
    logits = model.language_model(c[:,:-1]).logits[:,p['prefix']-1:,:].astype(mx.float32)
    direct_lp = mx.take_along_axis(nn.log_softmax(logits,axis=-1),c[:,p['prefix']:][...,None],axis=-1).sum()
    mx.eval(dloss,dgrad,identity_grad,ce,lp,direct_lp)
    dg,ig = dict(tree_flatten(dgrad)),dict(tree_flatten(identity_grad))
    diffs = {k:float(mx.max(mx.abs(dg[k].astype(mx.float32)-ig[k].astype(mx.float32))).item()) for k in dg}
    norm = math.sqrt(sum(float(mx.sum(v.astype(mx.float32)**2).item()) for v in dg.values()))
    assert math.isfinite(norm) and norm > 0 and max(diffs.values()) <= 1e-5
    assert abs(dloss.item()-math.log(2)) <= 1e-5
    assert abs(lp.item()+ce.item()*p['chosen_target_tokens']) <= 1e-4
    assert abs(lp.item()-direct_lp.item()) <= 1e-4
    save(run/'outputs/objective-probe.json', {'status':'PASS','segment_id':p['segment_id'], 'DPO_at_parent':dloss.item(),
        'expected_log2':math.log(2),'log2_tolerance':1e-5,'sequence_logp':lp.item(),'direct_logsoftmax_gather_sum':direct_lp.item(),
        'chosen_CE_mean':ce.item(),'chosen_tokens':p['chosen_target_tokens'], 'gradient_identity_max_difference':max(diffs.values()),
        'gradient_norm':norm,'gradient_tensor_count':len(dg),'gradient_differences':diffs,'formal_optimizer_updates':0})
    # Independent decomposition probes check the added scalar and all adapter gradients.
    total,total_grad = objective_gradient(model,c,r,p['prefix'],mx.array(rr['chosen_logp']),mx.array(rr['rejected_logp']))
    ce_value,ce_grad = nn.value_and_grad(model,ce_only)(model,c,r,p['prefix'],mx.array(rr['chosen_logp']),mx.array(rr['rejected_logp']))
    mx.eval(total,total_grad,ce_value,ce_grad)
    tg,cg=dict(tree_flatten(total_grad)),dict(tree_flatten(ce_grad))
    expected_grad={k:ig[k]+alpha*cg[k] for k in dg}
    gd={k:float(mx.max(mx.abs(tg[k]-expected_grad[k])).item()) for k in dg}
    error_sq=sum(float(mx.sum((tg[k]-expected_grad[k])**2).item()) for k in dg)
    expected_sq=sum(float(mx.sum(expected_grad[k]**2).item()) for k in dg)
    rel=math.sqrt(error_sq/max(expected_sq,1e-30))
    assert abs(total.item()-(dloss.item()+alpha*ce_value.item()))<1e-4
    assert max(gd.values())<=1e-4 and rel<=1e-5, (max(gd.values()),rel)
    save(run/'outputs/retention-objective-probe.json',{'status':'PASS','alpha':alpha,'combined_loss':total.item(),
        'independent_DPO':dloss.item(),'independent_chosen_mean_CE':ce_value.item(),
        'gradient_tensors':len(gd),'gradient_sum_max_absolute_error':max(gd.values()),'gradient_sum_relative_L2_error':rel,
        'absolute_tolerance':1e-4,'relative_tolerance':1e-5,'formal_optimizer_updates':0,'identity':'at fixed parent beta/2*(-grad_logp_chosen+grad_logp_rejected)+alpha*grad_mean_chosen_CE','implementation':'separate component gradient accumulation'})
    del total,total_grad,ce_value,ce_grad,tg,cg,expected_grad,gd
    del dloss,dgrad,identity_grad,dg,ig,ce,lp,direct_lp,logits,c,r; gc.collect(); mx.clear_cache()

    def optimizer():return optim.Adam(learning_rate=cfg['learning_rate'],betas=[.9,.999],eps=1e-8,bias_correction=True)

    def update(opt,pair):
        t = time.monotonic(); chosen_lp,rejected_lp = pair_logps(pair); reference_row = ref[pair['segment_id']]
        model.train()
        loss,grads = objective_gradient(model,tensor(pair['chosen_tokens']),tensor(pair['rejected_tokens']),pair['prefix'],
                     mx.array(reference_row['chosen_logp']),mx.array(reference_row['rejected_logp']))
        grads,norm = optim.clip_grad_norm(grads,cfg['gradient_clip']); mx.eval(loss,norm,grads)
        l,g = float(loss.item()),float(norm.item()); assert math.isfinite(l) and math.isfinite(g)
        expected_margin = beta*((chosen_lp-rejected_lp)-(reference_row['chosen_logp']-reference_row['rejected_logp']))
        dpo_component = max(0,-expected_margin)+math.log1p(math.exp(-abs(expected_margin)))
        nll_component = -chosen_lp/pair['chosen_target_tokens']
        expected_loss = dpo_component + alpha*nll_component
        assert abs(l-expected_loss) < 1e-4, 'Forward objective/diagnostic inconsistency'
        opt.update(model,grads); mx.eval(model.trainable_parameters(),opt.state)
        return {'loss':l, 'dpo_component':dpo_component, 'chosen_NLL':nll_component, 'chosen_NLL_alpha':alpha, 'gradient_norm_before_clip':g, 'seconds':time.monotonic()-t, 'chosen_logp':chosen_lp,'rejected_logp':rejected_lp,
                'ref_chosen_logp':reference_row['chosen_logp'],'ref_rejected_logp':reference_row['rejected_logp'],'preference_margin':expected_margin}

    def checkpoint(folder,opt,step):
        assert not folder.exists(); save_adapter(model,folder/'adapters.safetensors')
        mx.save_safetensors(str(folder/'optimizer.safetensors'),dict(tree_flatten(opt.state)))
        assert int(opt.step.item()) == step
        return {'step':step,'folder':str(folder.relative_to(ROOT)),'files':[item(folder/f) for f in ['adapters.safetensors','optimizer.safetensors','adapter_config.json']]}

    opt = optimizer(); probe_record = update(opt,order[0])
    expected = dict(tree_flatten(model.trainable_parameters())); expected_opt = dict(tree_flatten(opt.state))
    checkpoint(run/'outputs/technical_probe',opt,1)
    model.load_weights(str(run/'outputs/technical_probe/adapters.safetensors'),strict=False)
    opt.state = tree_unflatten(list(mx.load(str(run/'outputs/technical_probe/optimizer.safetensors')).items()))
    mx.eval(model.trainable_parameters(),opt.state)
    assert all(mx.array_equal(v,dict(tree_flatten(opt.state))[k]).item() for k,v in expected_opt.items())
    assert all(mx.array_equal(v,dict(tree_flatten(model.trainable_parameters()))[k]).item() for k,v in expected.items())
    model.load_weights(list(original.items()),strict=False); mx.eval(model.trainable_parameters()); opt = optimizer()
    assert int(opt.step.item()) == 0
    destination = ROOT/'adapters'/run.name; destination.mkdir(exist_ok=False)
    last = 0; elapsed = 0.; chosen_count = 0; rejected_count = 0; checkpoints = []
    try:
        for step,pair in enumerate(order,1):
            record = update(opt,pair); last = step; elapsed += record['seconds']
            chosen_count += pair['chosen_target_tokens']; rejected_count += pair['rejected_target_tokens']
            if step == 1:
                actual = dict(tree_flatten(model.trainable_parameters())); actual_opt = dict(tree_flatten(opt.state))
                assert record['loss'] == probe_record['loss'] and record['gradient_norm_before_clip'] == probe_record['gradient_norm_before_clip']
                assert all(mx.array_equal(v,actual[k]).item() for k,v in expected.items())
                assert all(mx.array_equal(v,actual_opt[k]).item() for k,v in expected_opt.items())
                save(run/'outputs/technical-probe-audit.json', {'status':'PASS','all_adapter_and_Adam_tensors_equal':True,
                    'probe_save_reload_equal':True,'discarded_probe_updates':1,'formal_updates_at_audit':1,'initializer_reset':True})
                del expected,expected_opt,actual,actual_opt
            record.update(step=step,pass_number=1+(step-1)//27,segment_id=pair['segment_id'],
                chosen_tokens=pair['chosen_target_tokens'],rejected_tokens=pair['rejected_target_tokens'],
                optimized_rejected_tokens=pair['rejected_target_tokens'],
                learning_rate=float(opt.learning_rate.item()),peak_metal_gb=mx.get_peak_memory()/1e9)
            if arm=='dpo_control':
                old_step=read_jsonl(ROOT/cfg['cached_control_run']/'logs/train_steps.jsonl')[step-1]
                for field in ['step','segment_id','loss','gradient_norm_before_clip','chosen_logp','rejected_logp','preference_margin','learning_rate']:
                    assert record[field]==old_step[field], ('Control replay differs',step,field,record[field],old_step[field])
            append(run/'logs/train_steps.jsonl',record)
            if step == 1 or step%9 == 0:event(run,'training',**record)
            if step in cfg['checkpoints']:
                cp = checkpoint(destination/f'step-{step:04}',opt,step)
                value,details = native_validation(destination/f'step-{step:04}',step)
                cp['valid_loss']=value; checkpoints.append(cp)
                if arm=='dpo_control':
                    old_folder=ROOT/'adapters'/Path(cfg['cached_control_run']).name/f'step-{step:04}'
                    counts={}
                    for filename in ['adapters.safetensors','optimizer.safetensors']:
                        current=mx.load(str(destination/f'step-{step:04}'/filename)); previous=mx.load(str(old_folder/filename))
                        assert set(current)==set(previous)
                        assert all(mx.array_equal(v,previous[k]).item() for k,v in current.items()), ('Control state differs',step,filename)
                        counts[filename]=len(current)
                    old_valid=read(ROOT/cfg['cached_control_run']/f'outputs/valid_step_{step:04}.json')
                    assert value==old_valid['loss'] and details==old_valid['rows']
                    save(run/f'outputs/control-replay-{step:04}.json',{'status':'PASS','step':step,'every_step_loss_and_gradient_norm_exact':True,
                        'all_adapter_and_Adam_tensors_exact':True,'tensor_counts':counts,'full_native200_loss_and_rows_exact':True,
                        'cached_adapter':item(old_folder/'adapters.safetensors')})
                    del current,previous
                event(run,'validation',step=step,loss=value,swap=system_memory())
        assert last == int(opt.step.item()) == cfg['steps']
        assert chosen_count == spec['chosen_tokens_total']
        assert rejected_count == spec['rejected_tokens_total']
    except BaseException:
        if last and not (destination/f'recovery-{last:04}').exists():checkpoint(destination/f'recovery-{last:04}',opt,last)
        raise
    assert sha(refpath) == refhash, 'Fixed reference cache changed'
    final_pairs = []
    for pair in pairs:
        c,r = pair_logps(pair); rc = ref[pair['segment_id']]
        final_pairs.append({'segment_id':pair['segment_id'], 'chosen_logp':c,'rejected_logp':r,
            'ref_chosen_logp':rc['chosen_logp'],'ref_rejected_logp':rc['rejected_logp'],
            'chosen_change':c-rc['chosen_logp'],'rejected_change':r-rc['rejected_logp'],
            'preference_margin':beta*((c-r)-(rc['chosen_logp']-rc['rejected_logp']))})
    save(run/'outputs/training-pair-fit.json', {'scope':'TRAINING_PAIRS_ONLY_NOT_GENERALIZATION','rows':final_pairs,
        'positive_margins':sum(p['preference_margin']>0 for p in final_pairs),
        'both_likelihoods_lower':sum(p['chosen_change']<0 and p['rejected_change']<0 for p in final_pairs)})
    endpoint = endpoint_path(arm); before = checkpoints[-1]['valid_loss']
    del model,opt,keys,original; gc.collect(); mx.clear_cache()
    after,details = native_validation(endpoint,cfg['steps'],repeat=True); assert abs(after-before) <= 1e-7
    save(run/'outputs/reload-check.json', {'status':'PASS','full200_validation_loss_difference':after-before,'fresh_model':True})
    check_frozen()
    result = {'status':'COMPLETE','arm':arm,'chosen_NLL_alpha':alpha,'steps':last,'chosen_tokens':chosen_count,'optimized_rejected_tokens':rejected_count,
        'initial_valid_loss':initial_loss,'final_valid_loss':after,'checkpoints':checkpoints,'selected_step':cfg['steps'],
        'selection':'fixed final, not minimum-validation or regression choice','update_seconds':elapsed,
        'peak_metal_gb':mx.get_peak_memory()/1e9,'parent_sha256':cfg['initializer_sha256'],'reference_cache_sha256':refhash,
        'new_API_calls':0,'challenge_opened':False,'human_gold':False,'test_use':'exposed regression only'}
    save(run/'outputs/result.json',result); event(run,'complete',arm=arm,steps=last,validation_loss=after)
    state.update(status='complete',finished_utc=utc(),training_updates=last,
                 files=[item(f) for d in ['inputs','outputs','logs'] for f in sorted((run/d).rglob('*')) if f.is_file()])
    save(run/'run-manifest.json',state)

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--arm',choices=['dpo_control','anchored'],required=True); args = p.parse_args()
    try:main(args.arm)
    except BaseException:
        error = traceback.format_exc(); run = ROOT/read(PROTOCOL)['arms'][args.arm]['run']
        if run.exists():
            (run/'logs/failure.txt').write_text(error)
            state = read(run/'run-manifest.json'); state.update(status='failed',failure_utc=utc()); save(run/'run-manifest.json',state)
        raise
