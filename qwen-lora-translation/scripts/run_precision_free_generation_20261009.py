"""Registered complete greedy outputs, one frozen precision condition per process."""
import argparse,os,json,hashlib,time,traceback,gc
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];Q=ROOT/'reports/precision-free-generation-20261009'
def read(p):return json.loads(Path(p).read_text())
def utc():return datetime.now(timezone.utc).isoformat()
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(8*1024**2),b''):h.update(b)
 return h.hexdigest()
def save(p,x,exclusive=False):
 with Path(p).open('x' if exclusive else 'w') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def verify(items):
 for x in items:assert sha(x['path'])==x['sha256'],'SOURCE_DRIFT '+x['path']
def generate(mx,model,tok,prompt,plan):
 output=[];stop=None;failure=None;start=time.monotonic()
 try:
  cache=model.language_model.make_cache();x=mx.array([prompt],dtype=mx.int32)
  for _ in range(plan['max_new_tokens']):
   logits=model.language_model(x,cache=cache).logits;token=int(mx.argmax(logits[0,-1]).item())
   if token in plan['eos_ids']:stop=token;break
   output.append(token);x=mx.array([[token]],dtype=mx.int32)
   if mx.get_peak_memory()/1024**3>plan['observed_peak_stop_GiB']:raise RuntimeError('Observed memory boundary exceeded')
 except BaseException:failure=traceback.format_exc()
 return {'raw_text':tok.decode(output,skip_special_tokens=False),'generated_token_ids':output,'output_tokens':len(output),'stop_reason':'exception' if failure else 'eos' if stop is not None else 'max_tokens','stop_token_id':stop,'seconds':time.monotonic()-start,'failure_traceback':failure}
def main(key):
 plan=read(Q/'plan.json');assert key in plan['new_condition_keys'];spec=next(x for x in plan['conditions'] if x['key']==key)
 os.environ.update(MLX_ENABLE_TF32=spec['MLX_ENABLE_TF32'],HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
 freeze=read(Q/'execution-freeze.json');verify(plan['sources']);verify(freeze['files']);assert read(plan['workbook_prerequisite'])['status']=='PASS'
 out=Q/key;out.mkdir(exist_ok=False);rows=read(Q/'inputs.json')['prompts']
 import numpy as np
 import mlx.core as mx
 from mlx.utils import tree_flatten
 from mlx_vlm.utils import load_model
 from mlx_vlm.trainer.utils import apply_lora_layers
 from transformers import AutoTokenizer
 from grpo_precision import promote_floating_parameters
 tok=AutoTokenizer.from_pretrained(plan['base'],local_files_only=True,trust_remote_code=False)
 mx.set_memory_limit(plan['memory_limit_GiB']*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
 start=time.monotonic();model=apply_lora_layers(load_model(Path(plan['base']),lazy=False,strict=True,trust_remote_code=False),plan['adapter']);model.eval()
 promotion=promote_floating_parameters(model) if spec['promote_fp32'] else None
 fingerprint=lambda:[(n,hashlib.sha256(np.asarray(v).tobytes()).hexdigest()) for n,v in tree_flatten(model.trainable_parameters())]
 before=fingerprint();counts={'rows':0,'eos':0,'caps':0,'empty':0,'exceptions':0}
 save(out/'manifest.json',{'status':'RUNNING','pid':os.getpid(),'utc':utc(),'condition':spec,'promotion':promotion,'actual_env':os.environ['MLX_ENABLE_TF32'],'done':0},True)
 target=out/'generated-candidates.jsonl'
 for index,p in enumerate(rows,1):
  assert tok.apply_chat_template(p['messages'],tokenize=True,return_dict=False,add_generation_prompt=True,**plan['chat_template_kwargs'])==p['tokens']
  result=generate(mx,model,tok,p['tokens'],plan)
  with target.open('a') as f:f.write(json.dumps({'condition':key,'segment_id':p['segment_id'],'group_id':p['group_id'],'index':index,**result},ensure_ascii=False)+'\n')
  counts['rows']+=1;counts['eos']+=result['stop_reason']=='eos';counts['caps']+=result['stop_reason']=='max_tokens';counts['empty']+=not result['raw_text'].strip();counts['exceptions']+=bool(result['failure_traceback'])
  state={'status':'RUNNING','pid':os.getpid(),'utc':utc(),'condition':spec,'done':index,'counts':counts,'peak_metal_GiB':mx.get_peak_memory()/1024**3};save(out/'manifest.json',state);print(json.dumps(state),flush=True)
  if result['failure_traceback']:raise RuntimeError('Complete partial output and failure retained; no omitted candidate.')
  if mx.get_peak_memory()/1024**3>plan['observed_peak_stop_GiB']:raise RuntimeError('Resource boundary exceeded; output retained.')
  gc.collect();mx.clear_cache()
 after=fingerprint();assert before==after;verify(plan['sources']);verify(freeze['files']);assert counts['rows']==27
 complete={'status':'COMPLETE_TOKEN_AUDIT_AND_SEMANTIC_REVIEW_PENDING','utc':utc(),'pid':None,'condition':spec,'counts':counts,'promotion':promotion,'parameter_digest_before':before,'parameter_digest_after':after,'peak_metal_GiB':mx.get_peak_memory()/1024**3,'seconds':time.monotonic()-start,'generated_file':{'path':str(target),'sha256':sha(target)},'optimizer_updates':0,'COMET_calls':0,'API_calls':0}
 save(out/'complete.json',complete,True);save(out/'manifest.json',complete)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--condition',required=True);args=p.parse_args()
 try:main(args.condition)
 except BaseException:
  out=Q/args.condition;out.mkdir(exist_ok=True);f=out/f'failure-{time.time_ns()}.txt';f.write_text(traceback.format_exc());save(out/'failure-state.json',{'status':'FAILED','utc':utc(),'pid':None,'failure':str(f)});raise
