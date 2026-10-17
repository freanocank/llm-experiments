"""Fixed44-update,61-real-pair deployment-greedy DPO experiment with unchanged historical control."""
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

from deployment_priority_support_20261009 import *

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
    assert len(pairs) == len(data) == spec['pairs']
    for p, r in zip(pairs, data):
        assert p['segment_id'] == r['segment_id'] and p['chosen_tokens'] == r['tokens'] and p['prefix'] == r['prefix']
        assert p['chosen_target_tokens'] == r['target_tokens']
        assert p['chosen_tokens'][:p['prefix']] == p['rejected_tokens'][:p['prefix']]
    pairmap={p['segment_id']:p for p in pairs}; exposures=[pairmap[i] for i in read(package/'training-order.json')['ids']]; order=[exposures[i:i+2] for i in range(0,len(exposures),2)]
    control_steps=read_jsonl(ROOT/cfg['paired_control']['run']/'logs/train_steps.jsonl')
    assert len(order) == cfg['steps'] and all(len(g)==2 for g in order)
    save(run/'inputs/training_order.json', {'ids':[p['segment_id'] for p in exposures], 'groups':[[p['segment_id'] for p in g] for g in order], 'examples_seen':len(exposures), 'optimizer_updates':len(order), 'effective_batch_size':2, 'chosen_tokens':spec['chosen_tokens_total'],
         'rejected_tokens_in_DPO':spec['rejected_tokens_total'], 'same_update_and_exposure_budget_as_original53':True,'same_tokens_or_repetition_frequency_as_original53':False})
    save(run/'inputs/environment.json', {'versions':{n:metadata.version(n) for n in ['mlx','mlx-vlm','transformers','numpy']},
         'MLX_ENABLE_TF32':'0', 'training_floating_dtype':'float32', 'python':os.sys.executable, 'swap':system_memory()})
    def native_validation(checkpoint, step, *, repeat=False, verify_parent=False):
        tag=('reload_' if repeat else '')+f'valid_step_{step:04}'
        request=run/'inputs'/f'{tag}.json'; output=run/'outputs'/f'{tag}.json'
        save(request,{'arm':arm,'step':step,'adapter':item(checkpoint/'adapters.safetensors'),
            'package_valid':item(package/'canonical/valid.jsonl'),'repeat':repeat,'verify_parent':verify_parent},exclusive=True)
        gc.collect();mx.clear_cache()
        with (run/'logs'/f'{tag}.log').open('x') as log:
            subprocess.run([os.sys.executable,str(ROOT/'scripts/deployment_priority_native_valid_20261009.py'),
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
    event(run,'initializer_verified',arm=arm,valid_loss=initial_loss,pairs=spec['pairs'],steps=cfg['steps'],native_generation_exact=True)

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

    def dpo_loss(model, chosen, rejected, prefix, ref_c, ref_r):
        cp = sequence_logp(model,chosen,prefix)
        rp = sequence_logp(model,rejected,prefix)
        margin = cfg['DPO_beta'] * ((cp-rp)-(ref_c-ref_r))
        return mx.logaddexp(mx.array(0.,dtype=mx.float32),-margin),cp,rp

    refpath = run/'inputs/reference-logps.json'
    reference_source=ROOT/cfg['reference_cache_source']
    assert sha(reference_source)==cfg['reference_cache_sha256']
    cached=read(reference_source);verify([cached['parent'],cached['pairs']])
    assert cached['parent']['sha256']==cfg['initializer_sha256']
    legacy_pairs={p['segment_id']:p for p in read(Path(cached['pairs']['path']))}
    legacy_reference={r['segment_id']:r for r in cached['rows']}
    assert len(legacy_pairs)==len(legacy_reference)==53
    reference=[];new_cache_probes=[]
    for pair in pairs:
        identifier=pair['segment_id']
        if identifier in legacy_pairs:
            for field in ['chosen_tokens','rejected_tokens','prefix','chosen_target_tokens','rejected_target_tokens']:
                assert pair[field]==legacy_pairs[identifier][field],(identifier,field)
            row=legacy_reference[identifier]
            assert row['chosen_tokens']==pair['chosen_target_tokens'] and row['rejected_tokens']==pair['rejected_target_tokens']
            reference.append(row)
        else:
            model.train()
            (cache_loss,cp,rp),discarded_gradient=nn.value_and_grad(model,dpo_loss)(
                model,tensor(pair['chosen_tokens']),tensor(pair['rejected_tokens']),pair['prefix'],
                mx.array(0.,dtype=mx.float32),mx.array(0.,dtype=mx.float32))
            mx.eval(cache_loss,cp,rp,discarded_gradient)
            values=float(cp.item()),float(rp.item())
            finite=all(math.isfinite(v) for v in values) and all(bool(mx.all(mx.isfinite(v)).item()) for _,v in tree_flatten(discarded_gradient))
            assert finite, 'Nonfinite new reference graph; no parameter update'
            row={'segment_id':identifier,'chosen_logp':values[0],'rejected_logp':values[1],
                 'chosen_tokens':pair['chosen_target_tokens'],'rejected_tokens':pair['rejected_target_tokens']}
            reference.append(row);new_cache_probes.append({'segment_id':identifier,'full_chosen_sequence':len(pair['chosen_tokens']),
                 'full_rejected_sequence':len(pair['rejected_tokens']),'finite_gradient':True,'formal_updates':0})
            event(run,'new_reference_cached',done=len(new_cache_probes),total=spec['new_pairs'],segment_id=identifier)
            del cache_loss,cp,rp,discarded_gradient;gc.collect();mx.clear_cache()
    assert len(new_cache_probes)==spec['new_pairs'] and [r['segment_id'] for r in reference]==[p['segment_id'] for p in pairs]
    save(refpath,{'status':'PASS','parent':cached['parent'],'pairs':item(package/'preference-pairs.json'),'rows':reference,
         'sequence_reduction':'summed completion tokens including EOS','reference_forward':'same DPO value_and_grad auxiliary outputs, no updates',
         'legacy53_source':item(reference_source),'new_cache_probes':new_cache_probes,'formal_updates':0},exclusive=True)
    refhash=sha(refpath);ref={r['segment_id']:r for r in reference}
    beta = cfg['DPO_beta']

    def linear_parent_gradient(model, chosen, rejected, prefix):
        return beta/2 * (-sequence_logp(model,chosen,prefix)+sequence_logp(model,rejected,prefix))

    # The standard DPO derivative at theta=reference equals beta/2 times (chosen CE sum - rejected CE sum).
    def objective_probe(probe_pair, probe_file):
        p = probe_pair; c,r = tensor(p['chosen_tokens']),tensor(p['rejected_tokens']); rr = ref[p['segment_id']]
        model.train()
        (dloss,dc,dr),dgrad = nn.value_and_grad(model,dpo_loss)(model,c,r,p['prefix'],mx.array(rr['chosen_logp']),mx.array(rr['rejected_logp']))
        _,identity_grad = nn.value_and_grad(model,linear_parent_gradient)(model,c,r,p['prefix'])
        ce = loss_fn(model,c,p['prefix']); lp = sequence_logp(model,c,p['prefix'])
        logits = model.language_model(c[:,:-1]).logits[:,p['prefix']-1:,:].astype(mx.float32)
        direct_lp = mx.take_along_axis(nn.log_softmax(logits,axis=-1),c[:,p['prefix']:][...,None],axis=-1).sum()
        mx.eval(dloss,dgrad,identity_grad,ce,lp,direct_lp)
        dg,ig = dict(tree_flatten(dgrad)),dict(tree_flatten(identity_grad))
        diffs = {k:float(mx.max(mx.abs(dg[k].astype(mx.float32)-ig[k].astype(mx.float32))).item()) for k in dg}
        norm = math.sqrt(sum(float(mx.sum(v.astype(mx.float32)**2).item()) for v in dg.values()))
        passed=math.isfinite(norm) and norm>0 and max(diffs.values())<=1e-5 and abs(dloss.item()-math.log(2))<=1e-5 and abs(lp.item()+ce.item()*p['chosen_target_tokens'])<=1e-4 and abs(lp.item()-direct_lp.item())<=1e-4
        if not passed:
            failed=run/'outputs'/('failed-'+probe_file)
            tensor_files=[]
            for label,tensors in [('dpo',dg),('identity',ig)]:
                path=failed.with_name(failed.stem+'-'+label+'.safetensors');mx.save_safetensors(str(path),tensors);tensor_files.append(item(path))
            save(failed,{'status':'FAIL','full_pair_input':p,'reference':rr,'DPO_loss':float(dloss.item()),'gradient_differences':diffs,
                'CE_logp_difference':float(lp.item()+ce.item()*p['chosen_target_tokens']),'direct_logp_difference':float(lp.item()-direct_lp.item()),'files':tensor_files,'formal_updates':0},exclusive=True)
        assert passed,'DPO parent identity failure; full inputs/gradients retained'
        save(run/'outputs'/probe_file, {'status':'PASS','segment_id':p['segment_id'], 'DPO_at_parent':dloss.item(),
            'expected_log2':math.log(2),'log2_tolerance':1e-5,'sequence_logp':lp.item(),'direct_logsoftmax_gather_sum':direct_lp.item(),
            'chosen_CE_mean':ce.item(),'chosen_tokens':p['chosen_target_tokens'], 'gradient_identity_max_difference':max(diffs.values()),
            'gradient_norm':norm,'gradient_tensor_count':len(dg),'gradient_differences':diffs,'formal_optimizer_updates':0,'complete_chosen_sequence':len(p['chosen_tokens']),'complete_rejected_sequence':len(p['rejected_tokens'])})
        del dloss,dc,dr,dgrad,identity_grad,dg,ig,ce,lp,direct_lp,logits,c,r; gc.collect(); mx.clear_cache()
        return item(run/'outputs'/probe_file)
    probes=[objective_probe(pairs[0], 'objective-probe.json')]
    new_pairs=[p for p in pairs if p['segment_id'] not in legacy_pairs]
    assert len(new_pairs)==spec['new_pairs']
    for name,p in [('new-short',min(new_pairs,key=lambda p:max(len(p['chosen_tokens']),len(p['rejected_tokens'])))),('new-long',max(new_pairs,key=lambda p:max(len(p['chosen_tokens']),len(p['rejected_tokens']))))]:
        probes.append(objective_probe(p,'objective-probe-'+name+'.json'))
    longest=max(pairs,key=lambda p:max(len(p['chosen_tokens']),len(p['rejected_tokens'])))
    if longest['segment_id']!=pairs[0]['segment_id']:
        probes.append(objective_probe(longest, 'objective-probe-longest.json'))
    save(run/'outputs/all-objective-probes.json',{'status':'PASS','files':probes,'maximum_complete_sequence':max(max(len(p['chosen_tokens']),len(p['rejected_tokens'])) for p in pairs),'formal_updates':0},exclusive=True)

    def optimizer():return optim.Adam(learning_rate=cfg['learning_rate'],betas=[.9,.999],eps=1e-8,bias_correction=True)

    from accumulation_objective_20261003 import AccumulatedObjective
    objective=AccumulatedObjective(model,arm,cfg,ref,sequence_logp,loss_fn)
    accumulation_checks=[objective.probe(order[0],run/'outputs/accumulation-probe-short.json',save,item)]
    if longest['segment_id'] not in [p['segment_id'] for p in order[0]]:
        accumulation_checks.append(objective.probe([pairs[0],longest],run/'outputs/accumulation-probe-long.json',save,item))
    accumulation_checks.append(objective.probe([pairs[0],max(new_pairs,key=lambda p:max(len(p['chosen_tokens']),len(p['rejected_tokens'])))],run/'outputs/accumulation-probe-new-long.json',save,item))
    save(run/'outputs/all-accumulation-probes.json',{'status':'PASS','files':accumulation_checks,'formal_optimizer_updates':0,'aggregation':'mean raw gradients then one clip'},exclusive=True)

    def update(opt,group):
        t=time.monotonic();before_step=int(opt.step.item())
        grads,samples=objective.raw_gradients(group)
        assert int(opt.step.item())==before_step
        grads,norm=optim.clip_grad_norm(grads,cfg['gradient_clip']);mx.eval(grads,norm)
        g=float(norm.item());assert math.isfinite(g)
        opt.update(model,grads);mx.eval(model.trainable_parameters(),opt.state)
        assert int(opt.step.item())==before_step+1
        return {'loss':sum(x['loss'] for x in samples)/2,'gradient_norm_before_clip':g,'seconds':time.monotonic()-t,
                'samples':samples,'chosen_tokens':sum(x['chosen_tokens'] for x in samples),
                'rejected_tokens':sum(x['rejected_tokens'] for x in samples),'optimized_rejected_tokens':sum(x['optimized_rejected_tokens'] for x in samples),
                'chosen_logp':sum(x['chosen_logp'] for x in samples),'rejected_logp':sum(x['rejected_logp'] for x in samples),
                'preference_margin':sum(x['preference_margin'] for x in samples)/2,
                'effective_batch_size':2,'micro_batch_size':1,'clip_calls':1,'clipping_before_accumulation':False}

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
            chosen_count += record['chosen_tokens']; rejected_count += record['optimized_rejected_tokens']
            if step<=30:
                control=control_steps[step-1]
                assert record['loss']==control['loss'] and record['gradient_norm_before_clip']==control['gradient_norm_before_clip'],'Common prefix diverged'
                assert [p['segment_id'] for p in pair]==control['segment_ids']
                append(run/'logs/common-prefix-parity.jsonl',{'step':step,'loss_difference':0.,'gradient_norm_difference':0.})
            if step == 1:
                actual = dict(tree_flatten(model.trainable_parameters())); actual_opt = dict(tree_flatten(opt.state))
                assert record['loss'] == probe_record['loss'] and record['gradient_norm_before_clip'] == probe_record['gradient_norm_before_clip']
                assert all(mx.array_equal(v,actual[k]).item() for k,v in expected.items())
                assert all(mx.array_equal(v,actual_opt[k]).item() for k,v in expected_opt.items())
                save(run/'outputs/technical-probe-audit.json', {'status':'PASS','all_adapter_and_Adam_tensors_equal':True,
                    'probe_save_reload_equal':True,'discarded_probe_updates':1,'formal_updates_at_audit':1,'initializer_reset':True})
                del expected,expected_opt,actual,actual_opt
            record.update(step=step,schedule_phase=('common_unique61' if step<=30 else 'unique_to_priority_boundary' if step==31 else 'priority_tail'),segment_ids=[x['segment_id'] for x in pair],examples_seen=2*step,
                learning_rate=float(opt.learning_rate.item()),peak_metal_gb=mx.get_peak_memory()/1e9)
            append(run/'logs/train_steps.jsonl',record)
            if step == 1 or step%11 == 0:event(run,'training',**record)
            if step in cfg['checkpoints']:
                cp = checkpoint(destination/f'step-{step:04}',opt,step)
                value,details = native_validation(destination/f'step-{step:04}',step)
                if step==22:
                    control_folder=ROOT/'adapters'/Path(cfg['paired_control']['run']).name/'step-0022'
                    for filename,live in [('adapters.safetensors',dict(tree_flatten(model.trainable_parameters()))),('optimizer.safetensors',dict(tree_flatten(opt.state)))]:
                        saved_control=mx.load(str(control_folder/filename));assert set(live)==set(saved_control)
                        assert all(mx.array_equal(v,live[k]).item() for k,v in saved_control.items()),'Common22 LoRA/Adam mismatch'
                    save(run/'outputs/common22-tensors.json',{'status':'PASS','all_LoRA_and_Adam_exact':True,'control':str(control_folder)})
                cp['valid_loss']=value; checkpoints.append(cp)
                event(run,'validation',step=step,loss=value,swap=system_memory())
        assert last == int(opt.step.item()) == cfg['steps']
        assert chosen_count == spec['chosen_tokens_total']
        assert rejected_count == (spec['rejected_tokens_total'] if arm=='dpo' else 0)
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
    del objective,model,opt,keys,original; gc.collect(); mx.clear_cache()
    after,details = native_validation(endpoint,cfg['steps'],repeat=True); assert abs(after-before) <= 1e-7
    save(run/'outputs/reload-check.json', {'status':'PASS','full200_validation_loss_difference':after-before,'fresh_model':True})
    check_frozen()
    result = {'status':'COMPLETE','arm':arm,'steps':last,'examples_seen':cfg['steps']*2,'effective_batch_size':2,'chosen_tokens':chosen_count,'optimized_rejected_tokens':rejected_count,
        'initial_valid_loss':initial_loss,'final_valid_loss':after,'checkpoints':checkpoints,'selected_step':cfg['steps'],
        'selection':'fixed final, not minimum-validation or regression choice','update_seconds':elapsed,
        'peak_metal_gb':mx.get_peak_memory()/1e9,'parent_sha256':cfg['initializer_sha256'],'reference_cache_sha256':refhash,
        'new_API_calls':0,'challenge_opened':False,'human_gold':False,'test_use':'exposed regression only'}
    save(run/'outputs/result.json',result); event(run,'complete',arm=arm,steps=last,validation_loss=after)
    state.update(status='complete',finished_utc=utc(),training_updates=last,
                 files=[item(f) for d in ['inputs','outputs','logs'] for f in sorted((run/d).rglob('*')) if f.is_file()])
    save(run/'run-manifest.json',state)

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--arm',choices=['sft','dpo'],required=True); args = p.parse_args()
    try:main(args.arm)
    except BaseException:
        error = traceback.format_exc(); run = ROOT/read(PROTOCOL)['arms'][args.arm]['run']
        if run.exists():
            (run/'logs/failure.txt').write_text(error)
            state = read(run/'run-manifest.json'); state.update(status='failed',failure_utc=utc()); save(run/'run-manifest.json',state)
        raise
