"""Preregister and CPU-map fixed training-side branch contrasts; no model forward."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
from pathlib import Path
import json,hashlib,datetime
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/greedy-prefix-branch-diagnostic-20261009'
def read(p):return json.loads(Path(p).read_text())
def rows(p):return [json.loads(s) for s in Path(p).read_text().splitlines()]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def item(p):return {'path':str(Path(p).resolve()),'sha256':sha(p)}
def save(p,v):
 with Path(p).open('x') as f:f.write(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
now=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
 assert not OUT.exists(),'Do not duplicate an existing preparation.'
 OUT.mkdir()
 diag=ROOT/'reports/error-span-anchor-greedy-diagnostic-20261009';old=ROOT/'reports/error-span-diagnostic-20261009'
 dplan=read(diag/'plan.json');refplan=read(old/'plan.json')
 ppath=Path(dplan['prompts']);prompts={r['segment_id']:r for r in rows(ppath)}
 generated={r['segment_id']:r for r in rows(diag/'generated-candidates.jsonl')}
 original={r['segment_id']:r for r in refplan['rows']}
 selected={r['segment_id'] for r in read(diag/'review.json')['rows'] if r['selected']}
 assert len(selected)==8 and selected==set(original)
 archive=ROOT/'reports/error-span-anchor-queue-20261009/workbook-postcommit-check.json'
 assert read(archive)['status']=='PASS'
 specs=[
 ('EK2-595784b9dbe8d4782911','向我求见','请求我觐见','persistent_direction','Alternative full verb phrase; first difference is not uniquely a semantic decision.'),
 ('EK2-7098e971ce9cf6114767','被我们中最强壮的人代表的熊所阻止','被我们最强大的一位扮演的熊所阻止','maintained_semantic_control','Both phrases already express the correct relation; never label deployed wording negative.'),
 ('EK2-5428d2afd1ece137c39f',"[romance_target.Custom('FemaleMale')]仆人","[romance_target.Custom('FemaleMale')]仆人",'identical_retention_control','Identical phrase: no discriminative contrast and no claimed gain.'),
 ('EK2-964d0ce2e934a622d2fc','。','已经到来。','persistent_added_predicate','Reference period located directly after WorldDeadline; do not interpret variable without previous source review.'),
 ('EK2-c78d955f9360afd91369','我们没有发现任何[employer.GetTitledFirstNamePossessive]的印章和我们自己的智慧无法轻松解决的问题。','我们发现[employer.GetTitledFirstNamePossessive]封存的任何东西，我们的智慧都能轻易解决。','persistent_tool_relation_clause','Full original clause required for grammatical fit; earliest divergence includes sentence construction, not proof of causal error location.'),
 ('EK2-03729e49d96060c364d8','凡人士兵','人类士兵','persistent_scope','Mortal vs human scope; both nominal continuations fit the common prefix.'),
 ('EK2-25559f333d531b5ce20d','不被允许靠岸','没来得及靠岸','persistent_permission','Permission vs time; prefix ends after 甚至还; no invented target wording.'),
 ('EK2-e321fbb887614e9c288c','莫拉格·巴尔','莫拉格·巴尔','identical_retention_control','Name was already correct in G750; identical branches do not prove new learning.')]
 models={'G750':'adapters/2026-09-24_metricx_strong_sft_low_lr_01/step-0750','uniform61':'adapters/2026-10-08_deployment_round2_dpo_v2_01/step-0044','priority61':'adapters/2026-10-09_deployment_priority_dpo_01/step-0044','span61':'adapters/2026-10-09_error_span_anchor_dpo_01/step-0044'}
 inputs=[item(p) for p in [ppath,diag/'generated-candidates.jsonl',diag/'review.json',old/'plan.json',ROOT/'reports/error-span-anchor-20261009/decision-after-review.json',archive,Path(__file__)]]
 for adapter in models.values():inputs.extend(item(ROOT/adapter/f) for f in ['adapters.safetensors','adapter_config.json'])
 rr=[]
 for sid,reference,actual,kind,limit in specs:
  p,g,o=prompts[sid],generated[sid],original[sid]
  assert p['source']==o['source'] and p['project_target']==o['project_target']
  assert reference in o['project_target'] and g['raw_text'].count(actual)==1
  reference_start=(o['project_target'].index(o['chosen_span'])+len(o['chosen_span'])-1 if kind=='persistent_added_predicate' else o['project_target'].index(reference))
  assert o['project_target'][reference_start:reference_start+len(reference)]==reference
  rr.append({'segment_id':sid,'label':o['label'],'source':o['source'],'project_target':o['project_target'],'full_deployed_translation':g['raw_text'],'deployed_token_ids':g['generated_token_ids'],'prompt_tokens':p['tokens'],'messages':p['messages'],'reference_branch':reference,'reference_char_start':reference_start,'deployed_branch':actual,'deployed_char_start':g['raw_text'].index(actual),'kind':kind,'limitation':limit,'human_gold':False,'used_in_training':False})
 plan={'created_utc':now(),'status':'PREREGISTERED_BEFORE_ANY_GPU_RUN','hypothesis':'Check whether fixed project continuations remain disfavoured under a common actually deployed prefix despite reference-prefix likelihood changes. Diagnostic only, not cause established.','base':dplan['base'],'models':models,'anchor':'Fixed span61 captured greedy prefix for all four models, not each model own generated prefix.','rows':rr,'inputs':inputs,'logical_branch_pairs':32,'logical_branch_scores':64,'expected_distinct_sequences':56,'optimizer_updates':0,'new_generation':0,'API_calls':0,'COMET_calls':0,'precision':'Native model/adapter, MLX_ENABLE_TF32=1, same initial prompt prefill then one-token cached forced replay as original generator. Do not substitute full-sequence forward.','numerics':{'finite_required':True,'cross_entropy_logsoftmax_token_tolerance':1e-5,'span61_original_prefix_argmax_mismatches_allowed':0,'capacity_truncation':False,'memory_limit_GiB':16},'primary_measure':'At first token divergence, under exactly equal recorded token prefix: two candidate token logps and ranks, top20 tokens, argmax. If branches identical, contrast null, never count as successful preference.','secondary_measure':'Complete prescribed branch conditional token logps and length. Sums/means across differing lengths are descriptive, not unbiased probability of all semantically correct translations.','prefix_mapping':'Use exact recorded deployment token boundaries; if a phrase straddles a token, carry identical adjacent recorded characters to both branches. Preserve prompt and every prior token ID. Do not rewrite any project target, negative or training package.','interpretation':['Five previously persistent errors, three controls all retained. No cherry-picking after scores.','First divergence can reflect wording or sentence construction; not necessarily uniquely semantic error point.','Prefix and project branch combination is a diagnostic input only, never a new reference or synthetic training target.','32 branch pairs are fixed training-side observations, not independent accuracy or promotion evidence.','No optimizer or sampling; no EOS manufactured; complete archived translations remain intact.','If exact original span61 cache replay differs, preserve inputs/logits, stop attribution and diagnose implementation separately; do not relax gate.'],'workbook_prerequisite':item(archive),'next_training':'NONE_PREAUTHORIZED_BY_THIS_PROTOCOL; interpret diagnostic and preregister any different bounded intervention separately.'}
 save(OUT/'plan.json',plan)
 from transformers import AutoTokenizer
 tok=AutoTokenizer.from_pretrained(plan['base'],local_files_only=True,trust_remote_code=False)
 mapped=[]
 for row in rr:
  ids=row['deployed_token_ids'];text=row['full_deployed_translation'];start=row['deployed_char_start'];end=start+len(row['deployed_branch'])
  assert tok.decode(ids,skip_special_tokens=False)==text
  boundaries=[(i,len(tok.decode(ids[:i],skip_special_tokens=False))) for i in range(len(ids)+1) if text.startswith(tok.decode(ids[:i],skip_special_tokens=False))]
  left=max((z for z in boundaries if z[1]<=start),key=lambda z:z[1]);right=min((z for z in boundaries if z[1]>=end),key=lambda z:z[1])
  keep=ids[:left[0]];actual_ids=ids[left[0]:right[0]]
  padding_left=text[left[1]:start];padding_right=text[end:right[1]]
  alt_text=padding_left+row['reference_branch']+padding_right
  alt_ids=tok.encode(alt_text,add_special_tokens=False)
  assert tok.decode(keep,skip_special_tokens=False)==text[:left[1]]
  assert tok.decode(keep+actual_ids,skip_special_tokens=False)==text[:right[1]]
  assert tok.decode(keep+alt_ids,skip_special_tokens=False)==text[:start]+row['reference_branch']+padding_right
  common=0
  while common<min(len(actual_ids),len(alt_ids)) and actual_ids[common]==alt_ids[common]:common+=1
  same=actual_ids==alt_ids
  assert same or common<min(len(actual_ids),len(alt_ids)),'Branch prefix nesting requires separate protocol, do not fabricate EOS.'
  assert len(row['prompt_tokens'])+len(keep)+max(len(actual_ids),len(alt_ids))<=1024
  mapped.append({'segment_id':row['segment_id'],'label':row['label'],'kind':row['kind'],'prompt_tokens':row['prompt_tokens'],'captured_prefix_token_ids':keep,'captured_prefix_text':text[:left[1]],'deployment_branch_token_ids':actual_ids,'project_branch_token_ids':alt_ids,'deployment_branch_text_with_token_padding':tok.decode(actual_ids,skip_special_tokens=False),'project_branch_text_with_token_padding':alt_text,'common_branch_tokens':common,'identical_branches':same,'first_deployment_token_id':None if same else actual_ids[common],'first_project_token_id':None if same else alt_ids[common],'captured_prefix_plus_common':keep+actual_ids[:common],'char_boundary_padding':{'left':padding_left,'right':padding_right},'left_token_index':left[0],'right_token_index':right[0],'optimizer_updates':0})
 distinct=sum(1 if r['identical_branches'] else 2 for r in mapped)*4
 assert distinct==56
 assert all(sha(x['path'])==x['sha256'] for x in plan['inputs'])
 save(OUT/'token-mapping.json',{'status':'PASS_CPU_ONLY','utc':now(),'plan':item(OUT/'plan.json'),'rows':mapped,'distinct_logical_sequences':distinct,'logical_branch_scores':64,'GPU_runs':0})
 save(OUT/'state.json',{'status':'CPU_MAPPING_COMPLETE_GPU_RUNNER_NOT_IMPLEMENTED','utc':now(),'pid':None,'GPU_runs':0,'optimizer_updates':0,'plan':item(OUT/'plan.json'),'next':'Implement cache replay runner and independent verifier; do not claim running or numerical probes passed.'})
 print(json.dumps({'status':'CPU_PASS_GPU_NOT_RUN','rows':len(mapped),'distinct_sequences':distinct,'identical_controls':sum(x['identical_branches'] for x in mapped)},ensure_ascii=False))
if __name__=='__main__':main()
