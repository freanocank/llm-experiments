"""Independent actual budget, objective, reload and paired-data audit."""
import math
from collections import Counter
from deployment_sft_support_20261008 import *

def verify_training():
    check_frozen();cfg=read(PROTOCOL);spec=cfg['arms']['sft'];run=ROOT/spec['run']
    m=read(run/'run-manifest.json');assert m['status']=='complete' and m['training_updates']==44;verify(m['files'])
    pairs=read(PACKAGE/'preference-pairs.json');assert len(pairs)==53
    exposures=(pairs*2)[:88];old=ROOT/cfg['paired_control']['run'];oldorder=read(old/'inputs/training_order.json');order=read(run/'inputs/training_order.json')
    assert order['ids']==oldorder['ids']==[p['segment_id'] for p in exposures]
    assert order['groups']==oldorder['groups']==[[p['segment_id'] for p in exposures[i:i+2]] for i in range(0,88,2)]
    assert Counter(p['coverage_origin'] for p in exposures)==spec['exposure_origins']
    assert Counter(Counter(p['segment_id'] for p in exposures).values())=={int(k):v for k,v in spec['frequency_counts'].items()}
    assert sha(run/'inputs/reference-logps.json')==cfg['reference_cache_sha256']
    cache=read(run/'inputs/reference-logps.json');verify([cache['parent'],cache['pairs']]);assert cache['parent']['sha256']==cfg['initializer_sha256'];ref={x['segment_id']:x for x in cache['rows']}
    steps=read_jsonl(run/'logs/train_steps.jsonl');assert len(steps)==44;chosen=0
    for i,x in enumerate(steps,1):
        group=exposures[(i-1)*2:i*2];assert x['step']==i and x['examples_seen']==2*i
        assert x['segment_ids']==[p['segment_id'] for p in group] and x['effective_batch_size']==2 and x['clip_calls']==1 and not x['clipping_before_accumulation']
        assert abs(x['learning_rate']-cfg['learning_rate'])<1e-12 and math.isfinite(x['gradient_norm_before_clip']) and x['gradient_norm_before_clip']>0
        for s,p in zip(x['samples'],group):
            assert s['segment_id']==p['segment_id'] and s['chosen_tokens']==p['chosen_target_tokens'] and s['optimized_rejected_tokens']==0
            assert s['ref_chosen_logp']==ref[p['segment_id']]['chosen_logp'] and s['ref_rejected_logp']==ref[p['segment_id']]['rejected_logp']
            assert abs(s['loss']+s['chosen_logp']/p['chosen_target_tokens'])<1e-4
        assert x['loss']==sum(s['loss'] for s in x['samples'])/2 and x['chosen_tokens']==sum(p['chosen_target_tokens'] for p in group) and x['optimized_rejected_tokens']==0
        chosen+=x['chosen_tokens']
    assert chosen==7731==spec['chosen_tokens_total']
    for filename,count in [('all-objective-probes.json',2),('all-sft-objective-probes.json',2),('all-accumulation-probes.json',2)]:
        index=read(run/'outputs'/filename);assert index['status']=='PASS' and len(index['files'])==count;verify(index['files'])
        for f in index['files']:
            p=read(f['path']);assert p['status']=='PASS' and p['gradient_tensor_count']==496 and p['formal_optimizer_updates']==0
            if filename=='all-objective-probes.json':assert p['gradient_identity_max_difference']<=1e-5 and abs(p['DPO_at_parent']-math.log(2))<=1e-5
            else:assert p['gradient_max_absolute_difference']<=1e-5 and p['gradient_relative_L2']<=1e-5 and p['loss_difference']<=1e-4
    assert read(run/'outputs/technical-probe-audit.json')['status']=='PASS' and read(run/'outputs/reload-check.json')['full200_validation_loss_difference']==0
    result=read(run/'outputs/result.json');assert result['status']=='COMPLETE' and result['steps']==result['selected_step']==44 and result['chosen_tokens']==7731 and result['optimized_rejected_tokens']==0 and result['examples_seen']==88
    assert result['parent_sha256']==cfg['initializer_sha256'] and [c['step'] for c in result['checkpoints']]==[22,44]
    for c in result['checkpoints']:verify(c['files']);assert len(read(run/f"outputs/valid_step_{c['step']:04}.json")['rows'])==200
    for step in [0,22,44]:assert len(read(run/f'outputs/valid_step_{step:04}.json')['rows'])==200
    preflight=read(QUEUE/'data-preflight.json');assert preflight['status']=='PASS';verify(preflight['files'])
    assert not any(any(v['checks'].values()) for k,v in preflight['isolation'].items() if k!='challenge_identity_only')
    assert preflight['isolation']['challenge_identity_only']['body_read'] is False
    return [{'arm':'deployment53_sft','steps':44,'pairs':53,'examples_seen':88,'budget':{'chosen':7731,'optimized_rejected':0},'same53_chosen_raw_tokens_and_exposure_order_as_frozen_DPO':True,'same_reference_cache_exact':True,'different_objective_normalization_and_negative_optimization_not_equal_compute':True,'run_manifest':item(run/'run-manifest.json')}]
