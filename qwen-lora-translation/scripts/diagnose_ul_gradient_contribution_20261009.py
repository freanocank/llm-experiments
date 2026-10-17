"""One frozen point per process; save full raw derivatives, never update."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='0')
import argparse,gc,hashlib,json,math,time,traceback
from pathlib import Path
import numpy as np
import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten
from mlx_vlm.utils import load_model
from mlx_vlm.trainer.utils import apply_lora_layers
from grpo_precision import promote_floating_parameters
from error_token_ul_objective_v9_20261009 import ErrorTokenULObjective
from run_ek2_sft import loss_fn
from replay_pilot_support_20260927 import read,save,item,verify,utc

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/ul-gradient-contribution-20261009'

def sequence_logp(model,tokens,prefix):
    logits=model.language_model(tokens[:,:-1]).logits[:,prefix-1:,:].astype(mx.float32)
    return -mx.sum(nn.losses.cross_entropy(logits,tokens[:,prefix:],reduction='none'))

def parameter_digest(model):
    h=hashlib.sha256();shapes={}
    for name,value in sorted(tree_flatten(model.trainable_parameters())):
        mx.eval(value);a=np.asarray(value);assert a.dtype==np.float32
        h.update(name.encode());h.update(str(a.shape).encode());h.update(a.tobytes())
        shapes[name]=list(a.shape)
    assert len(shapes)==496
    return h.hexdigest(),shapes

def main(key):
    plan=read(OUT/'plan.json');verify(plan['sources']);freeze=read(OUT/'execution-freeze.json');verify(freeze['files'])
    data=read(OUT/'inputs.json');cfg=read(plan['execution_config']['path'])
    point=next(x for x in plan['models'] if x['key']==key);dest=OUT/key;dest.mkdir(exist_ok=False)
    cfg['numeric_evidence_directory']=str(dest/'numeric-failures')
    started=time.monotonic();state={'status':'RUNNING','pid':os.getpid(),'utc':utc(),'model':key,'optimizer_updates':0,'gradient_sets_completed':0}
    save(dest/'state.json',state);save(dest/'execution-config.json',cfg,exclusive=True)
    mx.set_memory_limit(plan['soft_Metal_memory_GiB']*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    adapter=Path(point['adapter'])
    model=apply_lora_layers(load_model(Path(cfg['base_model']),lazy=False,strict=True,trust_remote_code=False),str(adapter))
    model.config.lora=read(adapter/'adapter_config.json');precision=promote_floating_parameters(model);model.train()
    digest,shapes=parameter_digest(model)
    save(dest/'initial-parameters.json',{'digest':digest,'shapes':shapes,'precision':precision,'adapter':item(adapter/'adapters.safetensors')},exclusive=True)
    reference={r['segment_id']:r for r in read(plan['reference']['path'])['rows']}
    expected=reference if key=='G750' else {r['segment_id']:r for r in read(plan['endpoint_fit']['path'])['rows']}
    objective=ErrorTokenULObjective(model,cfg,reference,sequence_logp,loss_fn,data['masks'])
    records=[]
    def peak_guard():
        peak=mx.get_peak_memory()/1024**3
        if peak>plan['stop_after_observed_peak_GiB']:
            save(dest/'resource-stop.json',{'peak_GiB':peak,'limit':plan['stop_after_observed_peak_GiB'],'utc':utc()},exclusive=True)
            raise RuntimeError('Observed Metal peak exceeds preregistered boundary; no optimizer update')
        return peak
    def archive_gradient(kind,pair,grads,scalar,numeric=None):
        flat=dict(tree_flatten(grads));assert set(flat)==set(shapes)
        host={k:np.asarray(v).copy() for k,v in flat.items()}
        assert all(v.dtype==np.float32 and np.isfinite(v).all() and list(v.shape)==shapes[k] for k,v in host.items())
        path=dest/(kind+'-'+pair['segment_id']+'.npz');np.savez_compressed(path,**host)
        row={'kind':kind,'segment_id':pair['segment_id'],'gradient':item(path),'tensor_count':len(host),'scalars':scalar,
             'norm_float64':math.sqrt(sum(float(np.sum(v.astype(np.float64)**2)) for v in host.values())),'peak_GiB':peak_guard()}
        if numeric is not None:
            path=dest/('logits-'+pair['segment_id']+'.npz');np.savez_compressed(path,**numeric);row['full_vocabulary']=item(path)
        records.append(row);save(dest/'records.json',{'rows':records})
        state.update(gradient_sets_completed=len(records),last_gradient=kind+' '+pair['segment_id'],utc=utc(),peak_GiB=peak_guard())
        save(dest/'state.json',state);print(json.dumps(state),flush=True)
    for pair in data['pairs']:
        sid=pair['segment_id'];model.train()
        (loss,cp,rp),grads=nn.value_and_grad(model,objective.base.single_loss)(model,pair)
        mx.eval(loss,cp,rp,grads)
        c,r,l=float(cp.item()),float(rp.item()),float(loss.item())
        scalar={'loss':l,'chosen_logp':c,'rejected_logp':r,'expected_chosen_logp':expected[sid]['chosen_logp'],
                'expected_rejected_logp':expected[sid]['rejected_logp'],
                'reference_chosen_logp':reference[sid]['chosen_logp'],'reference_rejected_logp':reference[sid]['rejected_logp']}
        # Save full derivatives before any numerical assertion can stop this attempt.
        archive_gradient('DPO',pair,grads,scalar)
        assert abs(c-expected[sid]['chosen_logp'])<=plan['logp_absolute_tolerance']
        assert abs(r-expected[sid]['rejected_logp'])<=plan['logp_absolute_tolerance']
        margin=plan['DPO_beta']*((c-r)-(reference[sid]['chosen_logp']-reference[sid]['rejected_logp']))
        independent=max(0.,-margin)+math.log1p(math.exp(-abs(margin)))
        assert abs(l-independent)<=plan['loss_absolute_tolerance']
        if key=='G750':assert abs(l-math.log(2))<=1e-5
        del loss,cp,rp,grads;gc.collect();mx.clear_cache()
        if data['masks'][sid]:
            value,grads,numeric=objective.primary_pullback(pair)
            archive_gradient('UL',pair,grads,{'loss':value,'alpha':plan['alpha'],'mask':data['masks'][sid],
                'probabilities':numeric['probabilities'].tolist()},numeric)
            del grads,numeric;gc.collect();mx.clear_cache()
    after,after_shapes=parameter_digest(model);assert digest==after and shapes==after_shapes
    verify(plan['sources']);verify(freeze['files'])
    result={'status':'COMPLETE_RAW_GRADIENTS_CPU_AUDIT_PENDING','utc':utc(),'point':key,'records':records,
        'gradient_sets':len(records),'initial_parameter_digest':digest,'final_parameter_digest':after,
        'actual_peak_GiB':peak_guard(),'elapsed_seconds':time.monotonic()-started,'optimizer_updates':0,
        'new_training_exposures':0,'new_translations':0,'COMET_calls':0,'API_calls':0,'inputs':item(OUT/'inputs.json'),
        'plan':item(OUT/'plan.json'),'execution_freeze':item(OUT/'execution-freeze.json')}
    assert len(records)==plan['different_DPO_items_per_point']+4
    save(dest/'result.json',result,exclusive=True);state.update(status=result['status'],utc=utc());save(dest/'state.json',state)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--point',choices=['G750','UL44'],required=True);args=parser.parse_args()
    try:main(args.point)
    except BaseException:
        dest=OUT/args.point;dest.mkdir(exist_ok=True)
        (dest/'failure.txt').write_text(traceback.format_exc())
        old=read(dest/'state.json') if (dest/'state.json').exists() else {}
        old.update(status='FAILED_INPUTS_AND_COMPLETED_GRADIENTS_RETAINED',utc=utc(),optimizer_updates=0);save(dest/'state.json',old)
        raise
