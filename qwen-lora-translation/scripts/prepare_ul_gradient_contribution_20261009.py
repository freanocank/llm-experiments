"""Register the bounded, zero-update four-mask diagnostic; no MLX import."""
from pathlib import Path
import json,hashlib,datetime
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/ul-gradient-contribution-20261009'
def read(p):return json.loads(Path(p).read_text())
def item(p):
    p=Path(p);return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def main():
    assert not OUT.exists(),'No duplicate diagnostic'
    cfg=read(ROOT/'configs/error_token_ul_execution_v9_20261009.json')
    pairs=read(ROOT/cfg['arms']['dpo']['package']/'preference-pairs.json')
    masks=read(cfg['focus_masks']['path']);byid={p['segment_id']:p for p in pairs}
    maskidx={p['segment_id']:p['mask'] for p in masks['rows']}
    order=read(cfg['training_order']['path'])
    groups=[{'historic_step':i+1,'ids':ids} for i,ids in enumerate(order['groups']) if any(maskidx[s] for s in ids)]
    assert [g['historic_step'] for g in groups]==[9,19,24,27,39]
    selected=list(dict.fromkeys(s for g in groups for s in g['ids']))
    targets=[s for s in selected if maskidx[s]];assert len(targets)==4
    run=ROOT/cfg['arms']['dpo']['run'];result=read(run/'outputs/result.json')
    endpoint=ROOT/next(c['folder'] for c in result['checkpoints'] if c['step']==44)
    models=[{'key':'G750','adapter':str(ROOT/cfg['initializer'])},{'key':'UL44','adapter':str(endpoint)}]
    sources=[ROOT/'docs/42-DPO与错词抑制梯度贡献诊断.md',Path(__file__),ROOT/'configs/error_token_ul_execution_v9_20261009.json',
        ROOT/'reports/error-token-ul-v9-queue-20261009/freeze.json',ROOT/'reports/error-token-ul-v9-queue-20261009/workbook-postcommit-check.json',
        ROOT/'reports/error-token-ul-v9-20261009/decision-after-review.json',ROOT/'reports/error-token-ul-v2-queue-20261009/cpu-independent-audit.json',
        ROOT/cfg['arms']['dpo']['package']/'preference-pairs.json',Path(cfg['focus_masks']['path']),Path(cfg['training_order']['path']),
        ROOT/cfg['reference_cache_source'],run/'outputs/training-pair-fit.json',run/'outputs/result.json']
    for m in models:
        sources += [Path(m['adapter'])/f for f in ['adapters.safetensors','adapter_config.json']]
    for f in read(ROOT/'reports/error-token-ul-v9-queue-20261009/freeze.json')['files']:
        assert item(f['path'])['sha256']==f['sha256'],f['path']
    assert len(pairs)==61 and len(order['ids'])==88
    assert sum(len(maskidx[s]) for g in groups for s in g['ids'])==7
    archive=read(ROOT/'reports/error-token-ul-v9-queue-20261009/workbook-postcommit-check.json');assert archive['status']=='PASS'
    plan={'status':'REGISTERED_BEFORE_NEW_GPU','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'hypothesis':'Measure relative size and directional agreement of fixed DPO and alpha0.1UL, including batch companion effects. No presumption that UL is too weak or conflicts.',
        'models':models,'groups':groups,'segment_ids':selected,'masked_segment_ids':targets,
        'source_pairs':item(ROOT/cfg['arms']['dpo']['package']/'preference-pairs.json'),
        'masks':item(cfg['focus_masks']['path']),'execution_config':item(ROOT/'configs/error_token_ul_execution_v9_20261009.json'),
        'reference':item(ROOT/cfg['reference_cache_source']),'endpoint_fit':item(run/'outputs/training-pair-fit.json'),
        'alpha':.1,'DPO_beta':.1,'gradient_clip':1.,'precision':'FP32 TF32=0 model and DPO; frozen v9 host64 UL normalization with two same-graph VJPs',
        'parameter_tensor_count':496,'different_DPO_items_per_point':len(selected),'UL_items_per_point':4,
        'expected_gradient_sets':2*(len(selected)+4),'logical_batch_count':10,'logical_masked_item_count':8,
        'DPO_chosen_actual_input_tokens_per_point':sum(len(byid[s]['chosen_tokens'])-1 for s in selected),
        'DPO_rejected_actual_input_tokens_per_point':sum(len(byid[s]['rejected_tokens'])-1 for s in selected),
        'UL_two_VJP_actual_input_tokens_per_point':2*sum(len(byid[s]['rejected_tokens'])-1 for s in targets),
        'optimizer_updates':0,'new_training_exposures':0,'new_translations':0,'COMET_calls':0,'API_calls':0,
        'soft_Metal_memory_GiB':16,'stop_after_observed_peak_GiB':24,'serial_GPU':True,
        'logp_absolute_tolerance':1e-5,'loss_absolute_tolerance':1e-4,
        'limitations':['Frozen parameter-point analysis, not historical step9/19/24/27/39 gradients.','Dot products and cosine do not encode Adam history or establish generation improvement.','No automatic new alpha, new epochs or model promotion.','No evaluator text used; challenge body sealed.'],
        'sources':[item(p) for p in dict.fromkeys(sources)]}
    OUT.mkdir();save(OUT/'plan.json',plan)
    save(OUT/'inputs.json',{'pairs':[byid[s] for s in selected],'masks':{s:maskidx[s] for s in selected},'groups':groups})
    save(OUT/'cpu-preparation-audit.json',{'status':'PASS','plan':item(OUT/'plan.json'),'inputs':item(OUT/'inputs.json'),
        'complete_pair_dictionaries_unchanged':True,'mask_count':4,'historic_groups':groups,'existing_frozen61_isolation_audit':item(ROOT/'reports/error-token-ul-v2-queue-20261009/cpu-independent-audit.json'),
        'challenge_body_read':False,'new_GPU_runs':0,'note':'No new tokenization or semantic truth claimed; all source hashes and original selected dictionaries/masks checked.'})
    save(OUT/'state.json',{'status':'CPU_PREPARED_RUNNER_NOT_YET_RUN','pid':None,'gradient_sets_completed':0,'optimizer_updates':0})
    print(json.dumps({'status':plan['status'],'DPO_items':len(selected),'masked':4,'gradient_sets':plan['expected_gradient_sets']}))
if __name__=='__main__':main()
