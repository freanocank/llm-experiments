"""CPU-only independent full token/prompt/cached baseline readback."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
from pathlib import Path
import hashlib,json
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];Q=ROOT/'reports/precision-free-generation-20261009'
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def main():
 assert not (Q/'independent-token-audit.json').exists();plan=read(Q/'plan.json');inputs=read(Q/'inputs.json');freeze=read(Q/'execution-freeze.json')
 for s in plan['sources']+freeze['files']:assert sha(s['path'])==s['sha256'],s['path']
 assert inputs['baseline']==lines(plan['baseline_cache']) and inputs['prompts']==lines(plan['prompts'])
 from transformers import AutoTokenizer
 tok=AutoTokenizer.from_pretrained(plan['base'],local_files_only=True,trust_remote_code=False);checks=[];n=0
 for key in plan['new_condition_keys']:
  c=read(Q/key/'complete.json');assert c['status']=='COMPLETE_TOKEN_AUDIT_AND_SEMANTIC_REVIEW_PENDING' and c['parameter_digest_before']==c['parameter_digest_after']
  assert c['peak_metal_GiB']<=plan['observed_peak_stop_GiB'];assert sha(c['generated_file']['path'])==c['generated_file']['sha256']
  generated=lines(c['generated_file']['path']);assert len(generated)==27 and [x['segment_id'] for x in generated]==plan['segment_ids']
  for p,r in zip(inputs['prompts'],generated):
   assert p['group_id']==r['group_id'] and r['condition']==key
   assert tok.apply_chat_template(p['messages'],tokenize=True,return_dict=False,add_generation_prompt=True,**plan['chat_template_kwargs'])==p['tokens']
   assert tok.decode(r['generated_token_ids'],skip_special_tokens=False)==r['raw_text'] and len(r['generated_token_ids'])==r['output_tokens']<=512
   assert r['stop_reason'] in ['eos','max_tokens'] and r['failure_traceback'] is None
   assert (r['stop_token_id'] in plan['eos_ids']) if r['stop_reason']=='eos' else (r['output_tokens']==512 and r['stop_token_id'] is None)
   n+=1
  counts={'rows':len(generated),'eos':sum(r['stop_reason']=='eos' for r in generated),'caps':sum(r['stop_reason']=='max_tokens' for r in generated),'empty':sum(not r['raw_text'].strip() for r in generated),'exceptions':0};assert counts==c['counts'];checks.append({'key':key,'counts':counts,'sha256':c['generated_file']['sha256'],'peak_metal_GiB':c['peak_metal_GiB']})
 assert n==81
 result={'status':'PASS_FULL_TOKENS_SEMANTIC_REVIEW_PENDING','utc':datetime.now(timezone.utc).isoformat(),'new_outputs':81,'cached_baseline_outputs':27,'checks':checks,'plan_sha256':sha(Q/'plan.json'),'execution_freeze_sha256':sha(Q/'execution-freeze.json'),'optimizer_updates':0,'COMET_calls':0,'API_calls':0,'human_gold':False}
 with (Q/'independent-token-audit.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
 print(json.dumps(result))
if __name__=='__main__':main()
