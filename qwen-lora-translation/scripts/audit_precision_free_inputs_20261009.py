"""Independent CPU-only check of the registered27 prompts and cached baseline."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
import hashlib,json,re,unicodedata
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];Q=ROOT/'reports/precision-free-generation-20261009'
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',s)).strip().casefold()
def main():
 p=read(Q/'plan.json');d=read(Q/'inputs.json')
 for f in p['sources']:assert sha(f['path'])==f['sha256'],f['path']
 original=[json.loads(x) for x in Path(p['prompts']).read_text().splitlines()];cache=[json.loads(x) for x in Path(p['baseline_cache']).read_text().splitlines()]
 assert d['prompts']==original and d['baseline']==cache and len(original)==len(cache)==27
 from transformers import AutoTokenizer
 tok=AutoTokenizer.from_pretrained(p['base'],local_files_only=True,trust_remote_code=False)
 ep=[ROOT/f'reports/ul-context-refresh-20261009/{s}.comparison.json' for s in ['dev200','regression300']];ev=[x for f in ep for x in read(f)]
 ids={x['segment_id'] for x in ev};groups={x['group_id'] for x in ev};sources={norm(x['source']) for x in ev}
 chp=ROOT/'data/prepared/ek2-real-v0.1/ids/challenge.jsonl';ch=[json.loads(x) for x in chp.read_text().splitlines()];assert len(ch)==100 and all(set(x)=={'segment_id','leakage_group_id'} for x in ch)
 ci={x['segment_id'] for x in ch};cg={x['leakage_group_id'] for x in ch}
 for r,c in zip(original,cache):
  assert r['segment_id']==c['segment_id'] and r['group_id']==c['group_id']
  assert tok.apply_chat_template(r['messages'],tokenize=True,return_dict=False,add_generation_prompt=True,**p['chat_template_kwargs'])==r['tokens']
  assert tok.decode(c['generated_token_ids'],skip_special_tokens=False)==c['raw_text'] and len(c['generated_token_ids'])==c['output_tokens']
  assert c['stop_reason']=='eos' and c['stop_token_id'] in p['eos_ids']
  assert r['segment_id'] not in ids|ci and r['group_id'] not in groups|cg and norm(r['source']) not in sources
 assert [x['segment_id'] for x in original]==p['segment_ids'] and len(set(p['segment_ids']))==27
 out={'status':'PASS_CPU_ONLY_NO_NEW_GENERATION','utc':datetime.now(timezone.utc).isoformat(),'plan_sha256':sha(Q/'plan.json'),'input_sha256':sha(Q/'inputs.json'),'prompts_retokenized':27,'baseline_full_raw_tokens_readback':27,'ID_group_NFKC_isolation':'PASS','challenge_identity_rows':100,'challenge_body_read':False,'sources_rehashed':len(p['sources']),'generation_runs':0,'new_outputs':0,'optimizer_updates':0,'runner':'NOT_IMPLEMENTED','audit_sources':[{'path':str(x),'sha256':sha(x)} for x in ep+[chp,Path(__file__)]]}
 with (Q/'cpu-independent-audit.json').open('x') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
 (Q/'state.json').write_text(json.dumps({'status':'CPU_VERIFIED_RUNNER_NOT_IMPLEMENTED','utc':out['utc'],'pid':None,'new_outputs':0,'optimizer_updates':0},indent=2)+'\n')
 print(json.dumps({k:v for k,v in out.items() if k!='audit_sources'}))
if __name__=='__main__':main()
