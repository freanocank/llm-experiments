"""Read-only independent identity, token and boundary audit; no GPU forward."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
import json,hashlib,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/greedy-prefix-branch-diagnostic-20261009'
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 plan=read(OUT/'plan.json');mapped=read(OUT/'token-mapping.json')
 assert mapped['plan']['sha256']==sha(OUT/'plan.json')
 assert all(sha(x['path'])==x['sha256'] for x in plan['inputs'])
 from transformers import AutoTokenizer
 tok=AutoTokenizer.from_pretrained(plan['base'],local_files_only=True,trust_remote_code=False)
 pairs={r['segment_id']:r for r in read(ROOT/'data/prepared/ek2-deployment-errors-round2-v2-20261008/preference-pairs.json')}
 views={r['segment_id']:r for r in mapped['rows']}
 norm=lambda s:__import__('re').sub(r'\s+',' ',__import__('unicodedata').normalize('NFKC',s)).strip().casefold()
 evalrows=sum((read(ROOT/f'reports/error-span-anchor-20261009/{split}.comparison.json') for split in ['dev200','regression300']),[])
 protected_ids={r['segment_id'] for r in evalrows};protected_groups={r['group_id'] for r in evalrows};protected_sources={norm(r['source']) for r in evalrows}
 results=[]
 for r in plan['rows']:
  sid=r['segment_id'];m=views[sid];p=pairs[sid]
  assert r['source']==p['source'] and r['project_target']==p['project_target']
  assert sid not in protected_ids and p['group_id'] not in protected_groups and norm(p['source']) not in protected_sources
  assert r['project_target'][r['reference_char_start']:r['reference_char_start']+len(r['reference_branch'])]==r['reference_branch']
  anchor=r['deployed_token_ids'];lo,hi=m['left_token_index'],m['right_token_index']
  assert anchor[:lo]==m['captured_prefix_token_ids'] and anchor[lo:hi]==m['deployment_branch_token_ids']
  assert r['prompt_tokens']==p['chosen_tokens'][:p['prefix']]
  assert tok.decode(anchor,skip_special_tokens=False)==r['full_deployed_translation']
  prefix=tok.decode(anchor[:lo],skip_special_tokens=False)
  a=tok.decode(anchor[lo:hi],skip_special_tokens=False)
  b=tok.decode(m['project_branch_token_ids'],skip_special_tokens=False)
  assert a==m['deployment_branch_text_with_token_padding'] and b==m['project_branch_text_with_token_padding']
  left,right=m['char_boundary_padding']['left'],m['char_boundary_padding']['right']
  assert a==left+r['deployed_branch']+right and b==left+r['reference_branch']+right
  assert prefix+left==r['full_deployed_translation'][:r['deployed_char_start']]
  c=m['common_branch_tokens'];at=m['deployment_branch_token_ids'];bt=m['project_branch_token_ids']
  assert at[:c]==bt[:c] and m['captured_prefix_plus_common']==anchor[:lo]+at[:c]
  if m['identical_branches']:
   assert at==bt and m['first_project_token_id'] is None and m['first_deployment_token_id'] is None
  else:
   assert at[c]!=bt[c] and at[c]==m['first_deployment_token_id'] and bt[c]==m['first_project_token_id']
  results.append({'segment_id':sid,'recorded_prefix_exact':True,'original_project_substring_exact':True,'isolation':'PASS_ID_GROUP_NFKC','identical_control':m['identical_branches'],'branch_context_tokens':len(r['prompt_tokens'])+lo+c})
 assert len(results)==8 and sum(r['identical_control'] for r in results)==2
 result={'status':'PASS_CPU_ONLY_GPU_NOT_RUN','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'rows':results,'frozen_sources':len(plan['inputs']),'logical_branch_pairs':32,'distinct_full_inputs':56,'numerical_GPU_probe':'NOT_RUN','cache_replay_argmax_identity':'NOT_RUN','model_updates':0,'challenge_body_opened':False,'challenge_isolation':'Inherited exact original61 membership; do not open challenge content.','plan_sha256':sha(OUT/'plan.json'),'mapping_sha256':sha(OUT/'token-mapping.json')}
 with (OUT/'cpu-independent-audit.json').open('x') as f:f.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
