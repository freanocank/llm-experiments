"""Exactly one derivative per fresh GPU process, unchanged frozen graph."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='0')
import argparse,gc,math,time,traceback,json
from pathlib import Path
import numpy as np
import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten
from mlx_vlm.utils import load_model
from mlx_vlm.trainer.utils import apply_lora_layers
from grpo_precision import promote_floating_parameters
from error_token_ul_objective_v9_20261009 import ErrorTokenULObjective
from diagnose_ul_gradient_contribution_20261009 import parameter_digest,sequence_logp
from run_ek2_sft import loss_fn
from replay_pilot_support_20260927 import read,save,item,verify,utc
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/ul-gradient-contribution-v2-20261009'
def main(job_index):
    plan=read(OUT/'plan.json');verify(plan['sources']);freeze=read(OUT/'execution-freeze.json');verify(freeze['files'])
    job=read(OUT/'jobs.json')[job_index];key,kind,sid=job['point'],job['kind'],job['segment_id']
    dest=OUT/f'job-{job_index:02}';dest.mkdir(exist_ok=False);started=time.monotonic()
    state={'status':'RUNNING','pid':os.getpid(),'job':job,'utc':utc(),'optimizer_updates':0};save(dest/'state.json',state)
    data=read(OUT/'inputs.json');pair=next(p for p in data['pairs'] if p['segment_id']==sid);cfg=read(plan['execution_config']['path'])
    cfg['numeric_evidence_directory']=str(dest/'numeric-failures');save(dest/'inputs.json',{'pair':pair,'mask':data['masks'][sid],'job':job},exclusive=True)
    point=next(p for p in plan['models'] if p['key']==key);adapter=Path(point['adapter'])
    mx.set_memory_limit(plan['soft_Metal_memory_GiB']*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    model=apply_lora_layers(load_model(Path(cfg['base_model']),lazy=False,strict=True,trust_remote_code=False),str(adapter))
    model.config.lora=read(adapter/'adapter_config.json');precision=promote_floating_parameters(model);model.train()
    before,shapes=parameter_digest(model);save(dest/'initial-parameters.json',{'digest':before,'shapes':shapes,'precision':precision},exclusive=True)
    reference={r['segment_id']:r for r in read(plan['reference']['path'])['rows']}
    expected=reference if key=='G750' else {r['segment_id']:r for r in read(plan['endpoint_fit']['path'])['rows']}
    objective=ErrorTokenULObjective(model,cfg,reference,sequence_logp,loss_fn,data['masks'])
    if kind=='DPO':
        (loss,cp,rp),grads=nn.value_and_grad(model,objective.base.single_loss)(model,pair);mx.eval(loss,cp,rp,grads)
        scalar={'loss':float(loss.item()),'chosen_logp':float(cp.item()),'rejected_logp':float(rp.item()),
            'expected_chosen_logp':expected[sid]['chosen_logp'],'expected_rejected_logp':expected[sid]['rejected_logp'],
            'reference_chosen_logp':reference[sid]['chosen_logp'],'reference_rejected_logp':reference[sid]['rejected_logp']}
        numeric=None
    else:
        value,grads,numeric=objective.primary_pullback(pair)
        scalar={'loss':value,'alpha':plan['alpha'],'mask':data['masks'][sid],'probabilities':numeric['probabilities'].tolist()}
    flat=dict(tree_flatten(grads));assert set(flat)==set(shapes)
    host={k:np.asarray(v).copy() for k,v in flat.items()}
    assert all(a.dtype==np.float32 and np.isfinite(a).all() and list(a.shape)==shapes[k] for k,a in host.items())
    np.savez_compressed(dest/'gradient.npz',**host)
    result={'point':key,'kind':kind,'segment_id':sid,'gradient':item(dest/'gradient.npz'),'tensor_count':496,'scalars':scalar,
        'norm_float64':math.sqrt(sum(float(np.sum(a.astype(np.float64)**2)) for a in host.values())),
        'peak_GiB':mx.get_peak_memory()/1024**3,'optimizer_updates':0,'plan':item(OUT/'plan.json'),'freeze':item(OUT/'execution-freeze.json')}
    if numeric is not None:
        np.savez_compressed(dest/'logits.npz',**numeric);result['full_vocabulary']=item(dest/'logits.npz')
    # Preserve scalar metadata as well as all raw tensors before either gate.
    save(dest/'raw-record.json',result,exclusive=True)
    assert result['peak_GiB']<=plan['stop_after_observed_peak_GiB'],'Observed Metal resource boundary exceeded'
    if kind=='DPO':
        assert abs(scalar['chosen_logp']-expected[sid]['chosen_logp'])<=plan['logp_absolute_tolerance']
        assert abs(scalar['rejected_logp']-expected[sid]['rejected_logp'])<=plan['logp_absolute_tolerance']
        margin=plan['DPO_beta']*((scalar['chosen_logp']-scalar['rejected_logp'])-(reference[sid]['chosen_logp']-reference[sid]['rejected_logp']))
        assert abs(scalar['loss']-(max(0.,-margin)+math.log1p(math.exp(-abs(margin)))))<=plan['loss_absolute_tolerance']
        if key=='G750':assert abs(scalar['loss']-math.log(2))<=1e-5
    after,after_shapes=parameter_digest(model);assert before==after and shapes==after_shapes
    verify(plan['sources']);verify(freeze['files'])
    result.update(status='COMPLETE_RAW_GRADIENT_CPU_AUDIT_PENDING',initial_parameter_digest=before,final_parameter_digest=after,
        elapsed_seconds=time.monotonic()-started,utc=utc(),new_training_exposures=0,new_translations=0,COMET_calls=0,API_calls=0)
    save(dest/'result.json',result,exclusive=True);state.update(status=result['status'],utc=utc());save(dest/'state.json',state)
    print(json.dumps({'job':job_index,'status':result['status'],'peak_GiB':result['peak_GiB']}),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--job',type=int,required=True);a=p.parse_args()
    try:main(a.job)
    except BaseException:
        d=OUT/f'job-{a.job:02}';d.mkdir(exist_ok=True);(d/'failure.txt').write_text(traceback.format_exc())
        state=read(d/'state.json') if (d/'state.json').exists() else {};state.update(status='FAILED',utc=utc(),optimizer_updates=0);save(d/'state.json',state);raise
