"""Fixed-token native cache replay, no sampling, optimizer or quality scoring."""
import os
os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', MLX_ENABLE_TF32='1', TOKENIZERS_PARALLELISM='false')
import fcntl
import gc
import hashlib
import json
import math
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/greedy-prefix-branch-diagnostic-20261009'
def utc():return datetime.now(timezone.utc).isoformat()
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def item(p):return {'path':str(Path(p).resolve()),'sha256':sha(p)}
def save(p,v,exclusive=False):
    with Path(p).open('x' if exclusive else 'w') as f:f.write(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def append(p,v):
    with Path(p).open('a') as f:f.write(json.dumps(v,ensure_ascii=False)+'\n')
def verify(items):
    for x in items:assert sha(x['path'])==x['sha256'],f'SOURCE_DRIFT: {x["path"]}'

def main():
    plan=read(OUT/'plan.json');mapping=read(OUT/'token-mapping.json')
    assert mapping['plan']['sha256']==sha(OUT/'plan.json')
    assert read(OUT/'cpu-independent-audit.json')['status']=='PASS_CPU_ONLY_GPU_NOT_RUN'
    assert read(plan['workbook_prerequisite']['path'])['status']=='PASS'
    verify(plan['inputs']);verify([plan['workbook_prerequisite']])
    assert not (OUT/'execution-freeze.json').exists(),'Preserve prior attempt; no duplicate replay.'
    lock=(OUT/'replay.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    files=[item(p) for p in [Path(__file__),OUT/'plan.json',OUT/'token-mapping.json',OUT/'cpu-independent-audit.json',ROOT/'scripts/generate_deployment_errors_20261008.py']]
    files += [item(p) for p in sorted(Path(plan['base']).iterdir()) if p.is_file()]
    execution={'utc':utc(),'files':files,'model_order':['span61','G750','uniform61','priority61'],
        'prompt_prefill':'One original full prompt call, no chunking.',
        'forced_replay':'Then one captured token per call with original cache. Native argmax evaluated before any probability calculations.',
        'full_branch_logits':'Save float32 conversion of every native next-token vocabulary vector for independent CPU recomputation.',
        'distinct_sequences':56,'logical_scores':64,'expected_branch_token_logits':416,'rank':'1 + count(logit > candidate_logit); competition ranks preserve ties.',
        'cache_reuse':'Fresh per branch, no shared mutable cache; identical control branch reuses identical result with explicit alias.',
        'optimizer_updates':0,'sampled_tokens':0,'API_calls':0,'COMET_calls':0}
    save(OUT/'execution-freeze.json',execution,True)
    save(OUT/'state.json',{'status':'RUNNING_CACHE_REPLAY','utc':utc(),'pid':os.getpid(),'completed_distinct_sequences':0,'completed_logical_scores':0,'optimizer_updates':0})
    (OUT/'logits').mkdir();(OUT/'failures').mkdir()
    import numpy as np
    import mlx.core as mx
    import mlx.nn as nn
    from mlx.utils import tree_flatten
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(plan['base'],local_files_only=True,trust_remote_code=False)
    mx.set_memory_limit(plan['numerics']['memory_limit_GiB']*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    tolerance=plan['numerics']['cross_entropy_logsoftmax_token_tolerance']
    plan_rows={r['segment_id']:r for r in plan['rows']}
    done=logical=total_branch_tokens=0;start=time.monotonic();models=[];files_out=[]

    def preserve_failure(reason,model_name,row,branch,j,native,details):
        directory=OUT/'failures'/f'{model_name}-{row["segment_id"]}-{branch}-{j:04d}'
        directory.mkdir(exist_ok=False)
        np.save(directory/'native_logits_float32.npy',np.asarray(native.astype(mx.float32)))
        save(directory/'full-input.json',{'reason':reason,'model':model_name,'branch':branch,'forced_index':j,
            'mapping':row,'original_source_reference_and_deployed_full_text':plan_rows[row['segment_id']],
            'details':details,'utc':utc()},True)
        raise RuntimeError(reason+'; complete input and logits retained in '+str(directory))

    def replay(model,model_name,row,branch):
        nonlocal total_branch_tokens
        sid=row['segment_id'];prefix=row['captured_prefix_token_ids']
        branch_ids=row['deployment_branch_token_ids'] if branch=='deployment' else row['project_branch_token_ids']
        forced=prefix+branch_ids;n=len(prefix);common=row['common_branch_tokens']
        cache=model.language_model.make_cache();x=mx.array([row['prompt_tokens']],dtype=mx.int32)
        prefix_argmax=[];prefix_logp=[];branch_argmax=[];lp=[];ce=[];errors=[];vectors=[];primary=None
        begin=time.monotonic()
        for j, token in enumerate(forced):
            logits=model.language_model(x,cache=cache).logits
            # Original deployed path evaluates this native argmax first.
            argmax=int(mx.argmax(logits[0,-1]).item())
            native=logits[0,-1]
            original_position = j<n or branch=='deployment' or j<n+common
            if model_name=='span61' and original_position and argmax!=token:
                preserve_failure('Exact captured native greedy replay mismatch',model_name,row,branch,j,native,
                    {'expected':token,'argmax':argmax,'prefix_argmax':prefix_argmax,'branch_argmax':branch_argmax})
            floating=native.astype(mx.float32)
            logprobs=nn.log_softmax(floating,axis=-1)
            selected=float(logprobs[token].item())
            if j<n:
                prefix_argmax.append(argmax);prefix_logp.append(selected)
            else:
                target=mx.array([token],dtype=mx.int32)
                independent=float(nn.losses.cross_entropy(floating[None,:],target,reduction='none')[0].item())
                difference=abs(selected+independent)
                values=np.asarray(floating)
                if not (np.isfinite(values).all() and math.isfinite(selected) and math.isfinite(independent) and difference<=tolerance):
                    preserve_failure('Nonfinite logits or token formula mismatch',model_name,row,branch,j,native,
                        {'logsoftmax':selected,'CE':independent,'difference':difference,'tolerance':tolerance})
                vectors.append(values.copy());lp.append(selected);ce.append(independent);errors.append(difference);branch_argmax.append(argmax)
                if not row['identical_branches'] and j==n+common:
                    candidate_ids=[row['first_deployment_token_id'],row['first_project_token_id']]
                    # Stable ID tie-break; preserve ties without arbitrary partition selection.
                    top_ids=list(map(int,np.argsort(-values,kind='stable')[:20]))
                    candidates=[]
                    for token_id in candidate_ids:
                        candidates.append({'token_id':token_id,'text':tok.decode([token_id],skip_special_tokens=False),
                            'native_logit_float32':float(values[token_id]),'logp':float(logprobs[token_id].item()),
                            'rank':1+int(np.count_nonzero(values>values[token_id]))})
                    primary={'branch_index':common,'common_context_token_count':len(row['prompt_tokens'])+n+common,
                        'argmax':argmax,'deployment':candidates[0],'project':candidates[1],
                        'project_minus_deployment_logp':candidates[1]['logp']-candidates[0]['logp'],
                        'top20':[{'token_id':t,'text':tok.decode([t],skip_special_tokens=False),'logit':float(values[t]),'logp':float(logprobs[t].item())} for t in top_ids],
                        'vector_sha256':hashlib.sha256(values.tobytes()).hexdigest()}
            if not math.isfinite(selected):
                preserve_failure('Nonfinite prefix logp',model_name,row,branch,j,native,{'logp':selected})
            x=mx.array([[token]],dtype=mx.int32)
        matrix=np.stack(vectors);assert matrix.shape[0]==len(branch_ids)
        target=OUT/'logits'/f'{model_name}__{sid}__{branch}.npy';np.save(target,matrix);files_out.append(item(target))
        record={'utc':utc(),'model':model_name,'segment_id':sid,'branch':branch,'identical_control':row['identical_branches'],
            'prompt_tokens':row['prompt_tokens'],'captured_prefix_tokens':prefix,'prescribed_branch_tokens':branch_ids,
            'prefix_argmax_ids':prefix_argmax,'prefix_token_logps':prefix_logp,'branch_argmax_ids':branch_argmax,
            'branch_token_logps':lp,'branch_cross_entropies':ce,'token_formula_absolute_differences':errors,
            'sum_logp':math.fsum(lp),'mean_logp':math.fsum(lp)/len(lp),'branch_tokens':len(lp),
            'primary':primary,'logits':item(target),'vocabulary_size':matrix.shape[1],'seconds':time.monotonic()-begin,
            'span61_original_path_exact':True if model_name=='span61' else None,'optimizer_updates':0,'sampled_tokens':0}
        total_branch_tokens+=len(lp)
        del matrix,vectors,cache,x,logits,native,floating,logprobs
        gc.collect();mx.clear_cache()
        return record

    for model_name in execution['model_order']:
        verify(plan['inputs']);verify(files)
        adapter=ROOT/plan['models'][model_name]
        model=apply_lora_layers(load_model(Path(plan['base']),lazy=False,strict=True,trust_remote_code=False),str(adapter));model.eval()
        dtypes={}
        for _,v in tree_flatten(model.parameters()):dtypes[str(v.dtype)]=dtypes.get(str(v.dtype),0)+1
        models.append({'name':model_name,'adapter':item(adapter/'adapters.safetensors'),'dtypes':dtypes})
        for row in mapping['rows']:
            records={}
            for branch in ['deployment','project']:
                if branch=='project' and row['identical_branches']:
                    reference=records['deployment']
                    alias={'model':model_name,'segment_id':row['segment_id'],'branch':'project','alias_of':'deployment','reason':'Exactly identical token IDs; no second independent sequence or contrast.','logits':reference['logits'],'primary':None,'sum_logp':reference['sum_logp'],'mean_logp':reference['mean_logp'],'branch_tokens':reference['branch_tokens'],'optimizer_updates':0}
                    append(OUT/'logical-aliases.jsonl',alias);logical+=1;continue
                record=replay(model,model_name,row,branch)
                if branch=='project':
                    previous=records['deployment']
                    assert record['primary']['vector_sha256']==previous['primary']['vector_sha256'],'Same common prefix produced different vectors; keep both attempts.'
                    assert record['prefix_argmax_ids']==previous['prefix_argmax_ids']
                append(OUT/'likelihoods.jsonl',record);records[branch]=record;done+=1;logical+=1
                state={'status':'RUNNING_CACHE_REPLAY','utc':utc(),'pid':os.getpid(),'model':model_name,'completed_distinct_sequences':done,'completed_logical_scores':logical,'expected_distinct_sequences':56,'peak_metal_gib':mx.get_peak_memory()/1024**3,'optimizer_updates':0,'sampled_tokens':0}
                save(OUT/'state.json',state);append(OUT/'events.jsonl',state);print(json.dumps(state),flush=True)
        del model;gc.collect();mx.clear_cache()
    verify(plan['inputs']);verify(files)
    assert done==56 and logical==64 and total_branch_tokens==416
    result={'status':'COMPUTE_COMPLETE_INDEPENDENT_AUDIT_PENDING','utc':utc(),'pid':None,'distinct_sequences':done,'logical_scores':logical,
        'saved_branch_vocabulary_vectors':total_branch_tokens,'models':models,'seconds':time.monotonic()-start,'peak_metal_gib':mx.get_peak_memory()/1024**3,
        'optimizer_updates':0,'sampled_tokens':0,'new_translation_generation':0,'API_calls':0,'COMET_calls':0,
        'full_logit_files':files_out,'files':[item(OUT/'execution-freeze.json'),item(OUT/'likelihoods.jsonl'),item(OUT/'logical-aliases.jsonl')]}
    save(OUT/'complete.json',result,True);save(OUT/'state.json',result)
    print('COMPLETE56_CACHE_REPLAYS_64_LOGICAL_BRANCHES_AUDIT_PENDING',flush=True)

if __name__=='__main__':
    try:main()
    except BaseException:
        p=OUT/f'failure-{time.time_ns()}.txt';p.write_text(traceback.format_exc())
        save(OUT/'state.json',{'status':'FAILED_FULL_INPUTS_RETAINED','utc':utc(),'pid':None,'failure':str(p),'optimizer_updates':0})
        raise
