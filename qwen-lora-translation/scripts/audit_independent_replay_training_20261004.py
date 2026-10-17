"""Independent CPU checks of budgets, scalar objectives and control adapter/Adam tensors."""
import math
import numpy as np
from safetensors.numpy import load_file
from independent_replay_support_20261004 import *

def verify_training():
    check_frozen();cfg=read(PROTOCOL);checks=[]
    selection=read(ROOT/cfg['replay_package']/'review-and-isolation.json')
    assert selection['status']=='PASS_SCOPED_DATA_ISOLATION_NOT_HUMAN_GOLD'
    assert selection['token_counts']['replay_supervised']==1661
    for population in selection['isolation'].values():assert not any(population.values())
    replay_rows=read(ROOT/cfg['replay_package']/'replay-examples.json')
    for arm,spec in cfg['arms'].items():
        run=ROOT/spec['run'];manifest=read(run/'run-manifest.json')
        assert manifest['status']=='complete' and manifest['training_updates']==44
        verify(manifest['files'])
        pairs=read(ROOT/spec['package']/'preference-pairs.json');assert len(pairs)==44
        assert sha(ROOT/spec['package']/'preference-pairs.json')==cfg['preference_sha256']
        exposures=pairs*2;order=[exposures[i:i+2] for i in range(0,88,2)]
        steps=read_jsonl(run/'logs/train_steps.jsonl');assert len(steps)==44
        budget={'chosen':0,'rejected':0,'replay':0}
        for i,(record,group,replay) in enumerate(zip(steps,order,replay_rows),1):
            assert record['step']==i and record['examples_seen']==2*i
            assert record['segment_ids']==[p['segment_id'] for p in group]
            assert record['effective_batch_size']==2 and record['clip_calls']==1 and not record['clipping_before_accumulation']
            for x,pair in zip(record['samples'],group):
                assert x['segment_id']==pair['segment_id'] and x['chosen_tokens']==pair['chosen_target_tokens'] and x['optimized_rejected_tokens']==pair['rejected_target_tokens']
                margin=cfg['DPO_beta']*((x['chosen_logp']-x['rejected_logp'])-(x['ref_chosen_logp']-x['ref_rejected_logp']))
                assert abs(margin-x['preference_margin'])<1e-10
                expected=max(0,-margin)+math.log1p(math.exp(-abs(margin)))
                assert abs(expected-x['loss'])<1e-4
            assert record['dpo_loss']==sum(x['loss'] for x in record['samples'])/2
            rep=record['replay'];assert rep['weight']==spec['replay_weight']
            if arm=='control':
                assert rep['loss'] is None and rep['forward_calls']==rep['optimized_tokens']==0
            else:
                assert rep['segment_id']==replay['segment_id'] and rep['group_id']==replay['group_id']
                assert rep['optimized_tokens']==replay['target_tokens'] and rep['forward_calls']==1 and math.isfinite(rep['loss'])
            assert record['loss']==record['dpo_loss']+spec['replay_weight']*(rep['loss'] or 0.)
            for field in ['chosen_tokens','optimized_rejected_tokens']:
                assert record[field]==sum(x[field] for x in record['samples'])
            assert record['replay_tokens']==rep['optimized_tokens']
            assert math.isfinite(record['gradient_norm_before_clip'])
            budget['chosen']+=record['chosen_tokens'];budget['rejected']+=record['optimized_rejected_tokens'];budget['replay']+=record['replay_tokens']
        assert budget=={'chosen':6888,'rejected':6678,'replay':spec['replay_tokens_total']}
        assert sha(run/'inputs/reference-logps.json')==cfg['reference_cache_sha256']
        for name in ['objective-probe.json','objective-probe-longest.json','technical-probe-audit.json','reload-check.json']:
            assert read(run/'outputs'/name)['status']=='PASS'
        probes=read(run/'outputs/all-accumulation-probes.json');assert probes['status']=='PASS';verify(probes['files'])
        for f in probes['files']:
            v=read(f['path']);assert v['status']=='PASS' and v['gradient_tensor_count']==496 and v['formal_optimizer_updates']==0
            assert v['gradient_max_absolute_difference']<=1e-5 and v['gradient_relative_L2']<=1e-5 and v['loss_difference']<=1e-4
        result=read(run/'outputs/result.json');assert result['status']=='COMPLETE' and result['steps']==44 and result['selected_step']==44
        assert result['replay_tokens']==spec['replay_tokens_total'] and result['chosen_tokens']==6888 and result['optimized_rejected_tokens']==6678
        for cp in result['checkpoints']:verify(cp['files'])
        assert read(run/'outputs/reload-check.json')['full200_validation_loss_difference']==0
        if arm=='control':
            oldrun=ROOT/cfg['pure_control_previous_run'];old=read_jsonl(oldrun/'logs/train_steps.jsonl')
            for a,b in zip(steps,old):
                for key in ['loss','gradient_norm_before_clip','chosen_logp','rejected_logp','preference_margin','samples','segment_ids']:
                    assert a[key]==b[key],(key,a['step'])
            exact=[]
            for step in [22,44]:
                parent=ROOT/'adapters'/oldrun.name/f'step-{step:04}'
                fresh=ROOT/'adapters'/run.name/f'step-{step:04}'
                for name in ['adapters.safetensors','optimizer.safetensors']:
                    left,right=load_file(parent/name),load_file(fresh/name)
                    assert left.keys()==right.keys()
                    assert all(np.array_equal(left[k],right[k]) for k in left),('PURE_CONTROL_TENSOR_DRIFT',step,name)
                    exact.append({'step':step,'file':name,'tensors':len(left),'max_absolute_difference':0.,'previous':item(parent/name),'new':item(fresh/name)})
                assert read(run/f'outputs/valid_step_{step:04}.json')['rows']==read(oldrun/f'outputs/valid_step_{step:04}.json')['rows']
            save(QUEUE/'control-reproduction-audit.json',{'status':'PASS','utc':utc(),'all44_loss_and_gradient_records_exact':True,
                'all22_and44_adapter_Adam_tensors_exact':True,'checkpoint_comparisons':exact,
                'reuse_previous500_generation_and_scores':'EXACT_REPRODUCTION_CACHE_NOT_NEW_MODEL_DRAW'},exclusive=not (QUEUE/'control-reproduction-audit.json').exists())
        checks.append({'arm':arm,'steps':44,'budget':budget,'run_manifest':item(run/'run-manifest.json')})
    return checks
