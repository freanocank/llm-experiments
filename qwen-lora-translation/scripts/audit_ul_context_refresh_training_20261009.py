"""CPU verification independent of the optimizer and combined objective code."""
import math
import numpy as np
from ul_context_refresh_support_20261009 import *

def verify_training():
    check_frozen();cfg=read(PROTOCOL);run=ROOT/cfg['arms']['dpo']['run']
    manifest=read(run/'run-manifest.json');assert manifest['status']=='complete' and manifest['training_updates']==44
    verify(manifest['files']);pairs=read(PACKAGE/'preference-pairs.json');by_id={p['segment_id']:p for p in pairs}
    assert len(by_id)==61 and pairs==read(read(PREREG)['source_pairs']['path'])
    order=read(run/'inputs/training_order.json');assert order==read(cfg['training_order']['path'])
    assert sha(run/'inputs/reference-logps.json')==cfg['reference_cache_sha256']
    ref={r['segment_id']:r for r in read(run/'inputs/reference-logps.json')['rows']}
    masks={r['segment_id']:r['mask'] for r in read(cfg['focus_masks']['path'])['rows']}
    contexts={r['segment_id']:r for r in read(cfg['auxiliary_contexts']['path'])['rows']}
    assert read(run/'inputs/auxiliary-contexts.json')==read(cfg['auxiliary_contexts']['path'])
    parity=read(run/'outputs/first-eight-update-parity.json');assert parity['status']=='PASS' and len(parity['rows'])==8
    assert all(not any(r['differences'].values()) for r in parity['rows'])
    steps=read_jsonl(run/'logs/train_steps.jsonl');assert len(steps)==44
    budget=dict(chosen=0,rejected=0,focus_tokens=0,focus_exposures=0,extra_serialized=0,extra_model_inputs=0)
    for i,record in enumerate(steps,1):
        ids=order['groups'][i-1];assert record['step']==i and record['examples_seen']==2*i and record['segment_ids']==ids
        assert record['effective_batch_size']==2 and record['clip_calls']==1 and not record['clipping_before_accumulation']
        assert abs(record['learning_rate']-1e-6)<1e-12 and math.isfinite(record['gradient_norm_before_clip'])
        assert record['gradient_norm_before_clip']>0 and len(record['samples'])==2
        for sample,sid in zip(record['samples'],ids):
            p=by_id[sid];mask=masks[sid];r=ref[sid]
            assert sample['segment_id']==sid and sample['chosen_tokens']==p['chosen_target_tokens']
            assert sample['optimized_rejected_tokens']==p['rejected_target_tokens'] and sample['focus_positions']==mask
            assert sample['local_alpha']==.1 and sample['focus_tokens']==len(mask)
            assert sample['ref_chosen_logp']==r['chosen_logp'] and sample['ref_rejected_logp']==r['rejected_logp']
            margin=.1*((sample['chosen_logp']-sample['rejected_logp'])-(r['chosen_logp']-r['rejected_logp']))
            dpo=max(0,-margin)+math.log1p(math.exp(-abs(margin)))
            assert abs(sample['preference_margin']-margin)<1e-10 and abs(sample['dpo_loss']-dpo)<1e-4
            assert math.isfinite(sample['error_unlikelihood']) and sample['error_unlikelihood']>=0
            assert sample['loss']==sample['dpo_loss']+.1*sample['error_unlikelihood']
            if not mask: assert sample['error_unlikelihood']==0 and sample['extra_focus_input_tokens']==0
            else:
                assert sample['extra_focus_input_tokens']==len(contexts[sid]['conditioning_tokens'])-1
                assert sample['extra_ul_discarded_pullback_input_tokens']==len(contexts[sid]['conditioning_tokens'])-1
                import hashlib,json
                context=contexts[sid]
                assert sample['UL_conditioning_refreshed']==context['refreshed']
                assert sample['UL_conditioning_tokens_sha256']==hashlib.sha256(json.dumps(context['conditioning_tokens'],separators=(',',':')).encode()).hexdigest()
                assert sample['UL_conditioning_target_ids']==context['target_token_ids']
                budget['focus_exposures']+=1;budget['extra_serialized']+=len(contexts[sid]['conditioning_tokens'])
                budget['extra_model_inputs']+=len(contexts[sid]['conditioning_tokens'])-1
            budget['chosen']+=p['chosen_target_tokens'];budget['rejected']+=p['rejected_target_tokens'];budget['focus_tokens']+=len(mask)
        for field in ['loss','dpo_loss']:assert record[field]==sum(r[field] for r in record['samples'])/2
        assert record['error_unlikelihood_average_over_batch']==sum(r['error_unlikelihood'] for r in record['samples'])/2
        for field in ['chosen_tokens','optimized_rejected_tokens','focus_tokens','extra_focus_input_tokens']:
            assert record[field]==sum(r[field] for r in record['samples'])
    assert budget==dict(chosen=7961,rejected=7788,focus_tokens=7,focus_exposures=5,extra_serialized=1631,extra_model_inputs=1626)
    for filename,count in [('all-objective-probes.json',4),('all-accumulation-probes.json',3),('all-ul-probes.json',10)]:
        info=read(run/'outputs'/filename);assert info['status']=='PASS' and len(info['files'])==count;verify(info['files'])
        for f in info['files']:
            p=read(f['path']);assert p['status']=='PASS' and p['gradient_tensor_count']==496 and p['formal_optimizer_updates']==0
            if filename=='all-objective-probes.json':
                assert abs(p['DPO_at_parent']-math.log(2))<=1e-5 and p['gradient_identity_max_difference']<=1e-5
            else:
                assert p['gradient_max_absolute_difference']<=1e-5 and p['gradient_relative_L2']<=1e-5 and p['loss_difference']<=1e-4
                if p.get('exact_required'):assert p['all_tensors_exact'] and p['loss_difference']==0
    # Recompute every masked full-vocabulary value independently from preserved logits.
    for i in range(1,5):
        formula=read(run/f'outputs/ul-{i}-formula.json');assert formula['status']=='PASS'
        verify([formula['full_selected_vocab_logits']])
        a=np.load(formula['full_selected_vocab_logits']['path']);z=a['logits'];ids=a['ids']
        maximum=np.max(z,axis=1);lse=maximum+np.log(np.exp(z-maximum[:,None]).sum(axis=1))
        logp=z[np.arange(len(ids)),ids]-lse;value=-np.log(-np.expm1(logp))
        assert np.isfinite(z).all() and np.isfinite(value).all()
        assert abs(float(value.mean())-formula['value'])<=1e-4
        assert np.allclose(np.exp(logp),formula['positive_bad_logit_derivatives'],rtol=0,atol=1e-12)
        assert np.all(a['detached_coefficient']<0)
    tech=read(run/'outputs/technical-probe-audit.json')
    assert tech['status']=='PASS' and tech['all_adapter_and_Adam_tensors_equal'] and tech['initializer_reset'] and tech['adapter_tensors']==496
    result=read(run/'outputs/result.json');assert result['steps']==result['selected_step']==44 and result['examples_seen']==88
    assert result['chosen_tokens']==7961 and result['optimized_rejected_tokens']==7788
    assert result['focus_supervised_token_exposures']==7 and result['extra_focus_actual_model_input_tokens']==1626
    assert result['extra_discarded_vjp_actual_model_input_tokens']==1626 and result['total_ul_actual_model_input_tokens']==3252
    assert sum(x['extra_ul_discarded_pullback_input_tokens'] for x in steps)==1626
    assert result['initial_valid_loss']==1.2347110283049827
    assert read(run/'outputs/reload-check.json')['full200_validation_loss_difference']==0
    assert [x['step'] for x in result['checkpoints']]==[22,44]
    for cp in result['checkpoints']:
        verify(cp['files']);assert len(read(run/f"outputs/valid_step_{cp['step']:04}.json")['rows'])==200
    preflight=read(QUEUE/'implementation-cpu-audit.json');assert preflight['status']=='PASS';verify(preflight['inputs'])
    return [dict(arm=cfg['result_key'],steps=44,pairs=61,examples_seen=88,budget=budget,
        all61_dictionaries_and88_order_exact=True,original_reference_bytes_exact=True,separate_components_verified=True,
        same_exposure_count_extra_compute=True,run_manifest=item(run/'run-manifest.json'))]
