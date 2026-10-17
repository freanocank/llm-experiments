"""Same61 fixed44 DPO plus separately differentiated four-error-token unlikelihood alpha0.1."""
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

from ul_context_refresh_support_20261009 import *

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
    order_source=read(cfg['training_order']['path']); verify([cfg['training_order'],cfg['focus_masks']])
    by_id={p['segment_id']:p for p in pairs}
    exposures=[by_id[s] for s in order_source['ids']]
    order=[[by_id[s] for s in g] for g in order_source['groups']]
    assert len(order)==44 and len(exposures)==88 and [p for g in order for p in g]==exposures
    assert exposures==(pairs*2)[:88]
    shutil.copyfile(cfg['training_order']['path'],run/'inputs/training_order.json')
    mask_rows=read(cfg['focus_masks']['path'])['rows']; masks={r['segment_id']:r['mask'] for r in mask_rows}
    assert len(masks)==61 and sum(bool(x) for x in masks.values())==4 and sum(map(len,masks.values()))==6
    assert sum(len(masks[p['segment_id']]) for p in exposures)==7
    contexts={r['segment_id']:r for r in read(cfg['auxiliary_contexts']['path'])['rows']}
    verify([cfg['auxiliary_contexts']])
    assert sum(len(contexts[p['segment_id']]['conditioning_tokens']) for p in exposures if masks[p['segment_id']])==1631
    assert sum(len(contexts[p['segment_id']]['conditioning_tokens'])-1 for p in exposures if masks[p['segment_id']])==1626
    shutil.copyfile(cfg['auxiliary_contexts']['path'],run/'inputs/auxiliary-contexts.json')
    shutil.copyfile(cfg['focus_masks']['path'],run/'inputs/focus-mask.json')
    shutil.copyfile(PREREG,run/'inputs/preregistered-protocol.json')
    save(run/'inputs/environment.json', {'versions':{n:metadata.version(n) for n in ['mlx','mlx-vlm','transformers','numpy']},
         'MLX_ENABLE_TF32':'0', 'training_floating_dtype':'float32', 'python':os.sys.executable, 'swap':system_memory()})
    def native_validation(checkpoint, step, *, repeat=False, verify_parent=False):
        tag=('reload_' if repeat else '')+f'valid_step_{step:04}'
        request=run/'inputs'/f'{tag}.json'; output=run/'outputs'/f'{tag}.json'
        save(request,{'arm':arm,'step':step,'adapter':item(checkpoint/'adapters.safetensors'),
            'package_valid':item(package/'canonical/valid.jsonl'),'repeat':repeat,'verify_parent':verify_parent},exclusive=True)
        gc.collect();mx.clear_cache()
        with (run/'logs'/f'{tag}.log').open('x') as log:
            subprocess.run([os.sys.executable,str(ROOT/'scripts/ul_context_refresh_native_valid_20261009.py'),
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
    assert read(cached['pairs']['path'])==pairs and len(cached['rows'])==61
    shutil.copyfile(reference_source,refpath)
    refhash=sha(refpath);ref={r['segment_id']:r for r in cached['rows']}
    save(run/'inputs/reference-provenance.json',{'status':'EXACT_FROZEN_SAME61_CACHE',
        'source':item(reference_source),'same_graph_parent_probes':'PENDING','new_reference_updates':0},exclusive=True)
    beta = cfg['DPO_beta']

    def linear_parent_gradient(model, chosen, rejected, prefix):
        return beta/2 * (-sequence_logp(model,chosen,prefix)+sequence_logp(model,rejected,prefix))

    # The standard DPO derivative at theta=reference equals beta/2 times (chosen CE sum - rejected CE sum).
    def objective_probe(probe_pair, probe_file):
        p = probe_pair; c,r = tensor(p['chosen_tokens']),tensor(p['rejected_tokens']); rr = ref[p['segment_id']]
        model.train()
        (dloss,dc,dr),dgrad = nn.value_and_grad(model,dpo_loss)(model,c,r,p['prefix'],mx.array(rr['chosen_logp']),mx.array(rr['rejected_logp']))
        mx.eval(dloss,dc,dr,dgrad)
        _,identity_grad = nn.value_and_grad(model,linear_parent_gradient)(model,c,r,p['prefix'])
        mx.eval(identity_grad)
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
    new_pairs=[p for p in pairs if masks[p['segment_id']]]
    assert len(new_pairs)==4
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

    from ul_context_refresh_objective_20261009 import ErrorTokenULObjective
    objective=ErrorTokenULObjective(model,cfg,ref,sequence_logp,loss_fn,masks)
    short_new=min(new_pairs,key=lambda p:max(len(p['chosen_tokens']),len(p['rejected_tokens'])))
    long_new=max(new_pairs,key=lambda p:max(len(p['chosen_tokens']),len(p['rejected_tokens'])))
    anchor_probes=objective.technical_probes(pairs[0],new_pairs,run/'outputs',save,item)
    save(run/'outputs/all-ul-probes.json',{'status':'PASS','files':anchor_probes,'formal_updates':0,
        'gradient_policy':'separate component derivatives; mean raw two examples; one clip afterwards'},exclusive=True)
    event(run,'unlikelihood_gradient_probes_passed',count=len(anchor_probes),formal_updates=0)

    def update(opt,group):
        t=time.monotonic();before_step=int(opt.step.item())
        grads,samples=objective.raw_gradients(group)
        assert int(opt.step.item())==before_step
        grads,norm=optim.clip_grad_norm(grads,cfg['gradient_clip']);mx.eval(grads,norm)
        g=float(norm.item());assert math.isfinite(g)
        opt.update(model,grads);mx.eval(model.trainable_parameters(),opt.state)
        assert int(opt.step.item())==before_step+1
        return {'loss':sum(x['loss'] for x in samples)/2,
                'dpo_loss':sum(x['dpo_loss'] for x in samples)/2,'error_unlikelihood_average_over_batch':sum(x['error_unlikelihood'] for x in samples)/2,
                'extra_ul_discarded_pullback_input_tokens':sum(x['extra_ul_discarded_pullback_input_tokens'] for x in samples),'focus_tokens':sum(x['focus_tokens'] for x in samples),'extra_focus_input_tokens':sum(x['extra_focus_input_tokens'] for x in samples),'gradient_norm_before_clip':g,'seconds':time.monotonic()-t,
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
    prior_steps=read_jsonl(ROOT/'runs/2026-10-09_error_token_ul_dpo_v9_01/logs/train_steps.jsonl')
    prefix_replay=[]
    last = 0; elapsed = 0.; chosen_count = 0; rejected_count = 0; checkpoints = []
    try:
        for step,pair in enumerate(order,1):
            record = update(opt,pair); last = step; elapsed += record['seconds']
            chosen_count += record['chosen_tokens']; rejected_count += record['optimized_rejected_tokens']
            if step == 1:
                actual = dict(tree_flatten(model.trainable_parameters())); actual_opt = dict(tree_flatten(opt.state))
                assert record['loss'] == probe_record['loss'] and record['gradient_norm_before_clip'] == probe_record['gradient_norm_before_clip']
                assert all(mx.array_equal(v,actual[k]).item() for k,v in expected.items())
                assert all(mx.array_equal(v,actual_opt[k]).item() for k,v in expected_opt.items())
                save(run/'outputs/technical-probe-audit.json', {'status':'PASS','all_adapter_and_Adam_tensors_equal':True,
                    'adapter_tensors':len(expected),'Adam_tensors':len(expected_opt),'probe_save_reload_equal':True,'discarded_probe_updates':1,'formal_updates_at_audit':1,'initializer_reset':True})
                del expected,expected_opt,actual,actual_opt
            record.update(step=step,pass_number=1+((step-1)*2)//spec['pairs'],pass_numbers=[1+(2*(step-1)+j)//spec['pairs'] for j in range(2)],segment_ids=[x['segment_id'] for x in pair],examples_seen=2*step,
                learning_rate=float(opt.learning_rate.item()),peak_metal_gb=mx.get_peak_memory()/1e9)
            if step<=8:
                previous=prior_steps[step-1]
                differences={k:record[k]-previous[k] for k in ['loss','dpo_loss','gradient_norm_before_clip']}
                if any(differences.values()):
                    save(run/'outputs/prefix-replay-failure.json',{'step':step,'current':record,'prior':previous,'differences':differences},exclusive=True)
                assert all(v==0 for v in differences.values()),'First8 unchanged updates differ; recover and stop'
                prefix_replay.append({'step':step,'differences':differences})
                if step==8:save(run/'outputs/first-eight-update-parity.json',{'status':'PASS','rows':prefix_replay,'tolerance':0},exclusive=True)
            append(run/'logs/train_steps.jsonl',record)
            if step == 1 or step%11 == 0:event(run,'training',**record)
            if step in cfg['checkpoints']:
                cp = checkpoint(destination/f'step-{step:04}',opt,step)
                value,details = native_validation(destination/f'step-{step:04}',step)
                cp['valid_loss']=value; checkpoints.append(cp)
                event(run,'validation',step=step,loss=value,swap=system_memory())
        assert last == int(opt.step.item()) == cfg['steps']
        assert chosen_count == spec['chosen_tokens_total']
        assert rejected_count == (spec['rejected_tokens_total'] if arm=='dpo' else 0)
    except BaseException:
        if last and not (destination/f'recovery-{last:04}').exists():checkpoint(destination/f'recovery-{last:04}',opt,last)
        raise
    assert sha(refpath) == refhash, 'Fixed reference cache changed'
    # All endpoint likelihood diagnostics use the same differentiated DPO graph as reference.
    final_pairs=[]
    pure=AccumulatedObjective(model,arm,cfg,ref,sequence_logp,loss_fn)
    for pair in pairs:
        (pl,c,r),discarded=nn.value_and_grad(model,pure.single_loss)(model,pair)
        mx.eval(pl,c,r,discarded); c=float(c.item());r=float(r.item());rc=ref[pair['segment_id']]
        assert all(bool(mx.all(mx.isfinite(v)).item()) for _,v in tree_flatten(discarded))
        final_pairs.append({'segment_id':pair['segment_id'],'chosen_logp':c,'rejected_logp':r,
            'ref_chosen_logp':rc['chosen_logp'],'ref_rejected_logp':rc['rejected_logp'],
            'chosen_change':c-rc['chosen_logp'],'rejected_change':r-rc['rejected_logp'],
            'preference_margin':beta*((c-r)-(rc['chosen_logp']-rc['rejected_logp']))})
        del discarded,pl;gc.collect();mx.clear_cache()
    save(run/'outputs/training-pair-fit.json', {'scope':'TRAINING_PAIRS_ONLY_NOT_GENERATION_CORRECTNESS',
        'path':'same differentiated DPO graph; all gradients discarded; no updates','rows':final_pairs,
        'positive_margins':sum(p['preference_margin']>0 for p in final_pairs),
        'both_likelihoods_lower':sum(p['chosen_change']<0 and p['rejected_change']<0 for p in final_pairs)})
    endpoint = endpoint_path(arm); before = checkpoints[-1]['valid_loss']
    del pure,objective,model,opt,keys,original; gc.collect(); mx.clear_cache()
    after,details = native_validation(endpoint,cfg['steps'],repeat=True); assert abs(after-before) <= 1e-7
    save(run/'outputs/reload-check.json', {'status':'PASS','full200_validation_loss_difference':after-before,'fresh_model':True})
    save(run/'outputs/UL-context-use.json',{'status':'PASS','auxiliary_contexts':item(run/'inputs/auxiliary-contexts.json'),'training_records_show_actual_input_hashes':True},exclusive=True)
    check_frozen()
    result = {'status':'COMPLETE','arm':arm,'steps':last,'examples_seen':cfg['steps']*2,'effective_batch_size':2,'chosen_tokens':chosen_count,'optimized_rejected_tokens':rejected_count,
        'focus_supervised_token_exposures':sum(x['focus_tokens'] for x in read_jsonl(run/'logs/train_steps.jsonl')),
        'extra_focus_actual_model_input_tokens':sum(x['extra_focus_input_tokens'] for x in read_jsonl(run/'logs/train_steps.jsonl')),
        'extra_focus_full_serialized_tokens':1631,'extra_discarded_vjp_actual_model_input_tokens':sum(x['extra_ul_discarded_pullback_input_tokens'] for x in read_jsonl(run/'logs/train_steps.jsonl')),'total_ul_actual_model_input_tokens':3252,'initial_valid_loss':initial_loss,'final_valid_loss':after,'checkpoints':checkpoints,'selected_step':cfg['steps'],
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
