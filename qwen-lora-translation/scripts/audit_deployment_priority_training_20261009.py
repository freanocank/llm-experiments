"""Independent CPU audit of the actual61-pair44-update experiment."""
import math
from collections import Counter
from deployment_priority_support_20261009 import *


def verify_training():
    check_frozen();cfg=read(PROTOCOL);spec=cfg['arms']['dpo'];run=ROOT/spec['run']
    manifest=read(run/'run-manifest.json');assert manifest['status']=='complete' and manifest['training_updates']==44
    verify(manifest['files']);pairs=read(PACKAGE/'preference-pairs.json');assert len(pairs)==spec['pairs']
    pairmap={p['segment_id']:p for p in pairs};exposures=[pairmap[i] for i in read(PACKAGE/'training-order.json')['ids']];assert len(exposures)==88 and len({p['segment_id'] for p in exposures})==spec['pairs']
    assert Counter(p['coverage_origin'] for p in exposures)==spec['exposure_origins']
    assert Counter(Counter(p['segment_id'] for p in exposures).values())=={int(k):v for k,v in spec['frequency_counts'].items()}
    legacy=read(ROOT/cfg['reference_cache_source']);verify([legacy['pairs'],legacy['parent']])
    oldpairs={p['segment_id']:p for p in read(Path(legacy['pairs']['path']))}
    oldrefs={r['segment_id']:r for r in legacy['rows']};cache=read(run/'inputs/reference-logps.json');ref={r['segment_id']:r for r in cache['rows']}
    assert len(ref)==spec['pairs'] and len(cache['new_cache_probes'])==spec['new_pairs'] and cache['formal_updates']==0
    verify([cache['parent'],cache['pairs'],cache['legacy53_source']]);assert cache['parent']['sha256']==cfg['initializer_sha256']
    for pair in pairs:
        identifier=pair['segment_id'];assert pair['chosen_tokens'][:pair['prefix']]==pair['rejected_tokens'][:pair['prefix']]
        assert len(pair['chosen_tokens'])-pair['prefix']==pair['chosen_target_tokens']
        assert len(pair['rejected_tokens'])-pair['prefix']==pair['rejected_target_tokens']
        assert max(len(pair['chosen_tokens']),len(pair['rejected_tokens']))<=1024
        if identifier in oldpairs:
            assert pair==oldpairs[identifier], identifier
            assert ref[identifier]==oldrefs[identifier]
        else:
            assert pair['coverage_origin']=='deployment_round2_greedy8' and pair['target_rewrite'] is False and pair['human_gold'] is False and pair['negative_rewrite'] is False and pair['negative_stop']=='eos'
            assert math.isfinite(ref[identifier]['chosen_logp']) and math.isfinite(ref[identifier]['rejected_logp'])
    steps=read_jsonl(run/'logs/train_steps.jsonl');assert len(steps)==44
    common=read_jsonl(run/'logs/common-prefix-parity.jsonl');assert [r['step'] for r in common]==list(range(1,31));assert all(r['loss_difference']==r['gradient_norm_difference']==0 for r in common)
    assert read(run/'outputs/common22-tensors.json')['all_LoRA_and_Adam_exact']
    current53=[p for p in pairs if p['coverage_origin']!='deployment_round2_greedy8'];current8=[p for p in pairs if p['coverage_origin']=='deployment_round2_greedy8']
    expected=list(pairs)
    for j in range(3):expected.extend(current8+[current53[j]])
    assert exposures==expected

    budget={'chosen':0,'rejected':0}
    for i,record in enumerate(steps,1):
        group=exposures[2*(i-1):2*i]
        assert record['step']==i and record['examples_seen']==2*i
        assert record['segment_ids']==[p['segment_id'] for p in group]
        assert record['effective_batch_size']==2 and record['clip_calls']==1 and not record['clipping_before_accumulation']
        assert record['learning_rate']==steps[0]['learning_rate'] and abs(record['learning_rate']-cfg['learning_rate'])<1e-12
        for x,pair in zip(record['samples'],group):
            assert x['segment_id']==pair['segment_id'] and x['chosen_tokens']==pair['chosen_target_tokens'] and x['optimized_rejected_tokens']==pair['rejected_target_tokens']
            assert x['ref_chosen_logp']==ref[pair['segment_id']]['chosen_logp'] and x['ref_rejected_logp']==ref[pair['segment_id']]['rejected_logp']
            margin=cfg['DPO_beta']*((x['chosen_logp']-x['rejected_logp'])-(x['ref_chosen_logp']-x['ref_rejected_logp']))
            assert abs(margin-x['preference_margin'])<1e-10
            assert abs(max(0,-margin)+math.log1p(math.exp(-abs(margin)))-x['loss'])<1e-4
        assert record['loss']==sum(x['loss'] for x in record['samples'])/2
        for field in ['chosen_tokens','optimized_rejected_tokens']:
            assert record[field]==sum(x[field] for x in record['samples'])
        assert math.isfinite(record['gradient_norm_before_clip']) and record['gradient_norm_before_clip']>0
        budget['chosen']+=record['chosen_tokens'];budget['rejected']+=record['optimized_rejected_tokens']
    assert budget=={'chosen':spec['chosen_tokens_total'],'rejected':spec['rejected_tokens_total']}
    identity=read(run/'outputs/all-objective-probes.json');assert identity['status']=='PASS';verify(identity['files'])
    assert len(identity['files'])==cfg['expected_single_probe_count'] and identity['formal_updates']==0
    for p in identity['files']:
        probe=read(p['path']);assert probe['status']=='PASS' and probe['gradient_tensor_count']==496 and probe['formal_optimizer_updates']==0
        assert probe['gradient_identity_max_difference']<=1e-5 and abs(probe['DPO_at_parent']-math.log(2))<=1e-5
    accumulation=read(run/'outputs/all-accumulation-probes.json');assert accumulation['status']=='PASS';verify(accumulation['files'])
    assert len(accumulation['files'])==cfg['expected_accumulation_probe_count']
    for p in accumulation['files']:
        probe=read(p['path']);assert probe['status']=='PASS' and probe['gradient_tensor_count']==496 and probe['formal_optimizer_updates']==0
        assert probe['gradient_max_absolute_difference']<=1e-5 and probe['gradient_relative_L2']<=1e-5 and probe['loss_difference']<=1e-4
    assert read(run/'outputs/technical-probe-audit.json')['status']=='PASS'
    assert read(run/'outputs/reload-check.json')['full200_validation_loss_difference']==0
    result=read(run/'outputs/result.json');assert result['status']=='COMPLETE' and result['steps']==result['selected_step']==44
    assert result['chosen_tokens']==spec['chosen_tokens_total'] and result['optimized_rejected_tokens']==spec['rejected_tokens_total'] and result['examples_seen']==88
    for cp in result['checkpoints']:verify(cp['files']);assert len(read(run/f"outputs/valid_step_{cp['step']:04}.json")['rows'])==200
    assert [cp['step'] for cp in result['checkpoints']]==[22,44]
    assert sha(run/'inputs/reference-logps.json')==result['reference_cache_sha256']
    preflight=read(QUEUE/'data-preflight.json');assert preflight['status']=='PASS'
    for population in ['dev200','exposed_regression300']:assert not any(preflight['isolation'][population]['checks'].values())
    assert preflight['isolation']['challenge_identity_only']['body_read'] is False
    return [{'arm':'priority61_dpo','steps':44,'pairs':spec['pairs'],'examples_seen':88,'budget':budget,
             'original53_references_and_full_dictionaries_exact':True,'new8_reference_cache_finite':True,
             'same_update_exposure_budget_not_token_or_repeat_matched':True,'run_manifest':item(run/'run-manifest.json')}]
