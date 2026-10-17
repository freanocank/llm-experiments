"""Register two genuine auxiliary conditioning sequences; DPO61 is unchanged."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
from pathlib import Path
from collections import Counter
import json, hashlib, copy, datetime
from transformers import AutoTokenizer
ROOT=Path(__file__).resolve().parents[1]
Q=ROOT/'reports/ul-context-refresh-queue-20261009'
P=ROOT/'configs/ul_context_refresh_20261009.json'
E=ROOT/'configs/ul_context_refresh_execution_20261009.json'
def read(p):return json.loads(Path(p).read_text())
def item(p):return {'path':str(p),'sha256':hashlib.sha256(Path(p).read_bytes()).hexdigest(),'bytes':Path(p).stat().st_size}
def save(p,d):
 with Path(p).open('x') as f:f.write(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def main():
 assert not Q.exists() and not P.exists() and not E.exists(),'No duplicate trial'
 prior=ROOT/'configs/error_token_ul_v9_20261009.json';pre=read(prior);cfg=read(ROOT/'configs/error_token_ul_execution_v9_20261009.json')
 evidence=ROOT/'reports/ul-prefix-coverage-20261009';diagnosis=read(evidence/'result.json');audit=read(evidence/'independent-audit.json')
 assert audit['status']=='PASS' and audit['result_sha256']==item(evidence/'result.json')['sha256']
 assert read(evidence/'interpretation.json')['status']=='ALL_FOUR_FULL_TEXTS_ACTUALLY_READ'
 for f in diagnosis['sources']:assert item(f['path'])['sha256']==f['sha256']
 pairs=read(pre['source_pairs']['path']);assert len(pairs)==61
 order=read(pre['training_order']['path']);assert order['ids']==[p['segment_id'] for p in (pairs*2)[:88]]
 tokenizer=AutoTokenizer.from_pretrained(pre['base_model'],local_files_only=True,trust_remote_code=False)
 original_inputs=read(evidence/'inputs.json')['rows'];prefix_by_id={r['segment_id']:r for r in diagnosis['rows']}
 changed=['EK2-03729e49d96060c364d8','EK2-25559f333d531b5ce20d'];contexts=[]
 mask_rows=[];old_masks={r['segment_id']:r for r in read(pre['focus_masks']['path'])['rows']}
 for r in original_inputs:
  sid=r['segment_id'];p=r['pair'];d=prefix_by_id[sid];prompt=r['actual_prompt'];old=old_masks[sid]
  refresh=sid in changed
  if refresh:
   occurrence=d['actual_all_occurrences'];assert len(occurrence)==1 and not occurrence[0]['answer_prefix_ids_equal']
   m=occurrence[0];answer=r['cached_generation']['generated_token_ids'];body=r['cached_generation']['raw_text']
   positions=list(range(m['token_start'],m['token_end_exclusive']))
   seq=prompt['tokens']+answer+d['training_answer_trailing_ids']
   assert tokenizer.apply_chat_template(prompt['messages']+[{'role':'assistant','content':body}],tokenize=True,return_dict=False,add_generation_prompt=False,**read(evidence/'plan.json')['chat_template_kwargs'])==seq
  else:
   body=p['rejected_candidate'];seq=p['rejected_tokens'];positions=old['mask'];answer=p['negative_generated_token_ids']
  assert tokenizer.decode(answer,skip_special_tokens=False)==body
  ids=[seq[p['prefix']+k] for k in positions];assert ids==old['target_token_ids']
  contexts.append({'segment_id':sid,'group_id':p['group_id'],'source':p['source'],'project_target':p['project_target'],
   'conditioning_text':body,'conditioning_tokens':seq,'prefix':p['prefix'],'mask':positions,'target_token_ids':ids,
   'core_text':old['core_text'],'covered_text':old['actual_overlapping_text'],'refreshed':refresh,
   'conditioning_provenance':'frozen UL v9 genuine greedy output' if refresh else 'unchanged original DPO negative',
   'original_DPO_negative':p['rejected_candidate'],'original_DPO_tokens':p['rejected_tokens'],
   'original_mask':old['mask'],'cached_generation':r['cached_generation'] if refresh else None})
 mapping={r['segment_id']:r for r in contexts}
 for p in pairs:
  c=mapping.get(p['segment_id']);mask_rows.append({'segment_id':p['segment_id'],'mask':c['mask'] if c else [],'conditioning_source':'auxiliary-contexts.json' if c else None})
 counts=Counter(order['ids']);full=sum(len(c['conditioning_tokens'])*counts[c['segment_id']] for c in contexts)
 inp=sum((len(c['conditioning_tokens'])-1)*counts[c['segment_id']] for c in contexts)
 assert full==1631 and inp==1626 and sum(len(c['mask'])*counts[c['segment_id']] for c in contexts)==7
 Q.mkdir();save(Q/'auxiliary-contexts.json',{'rows':contexts,'DPO_inputs_unchanged':True,'changed_ids':changed})
 save(Q/'focus-mask.json',{'rows':mask_rows,'position_basis':'answer token position within separate UL conditioning sequence, not DPO negative'})
 now=datetime.datetime.now(datetime.timezone.utc).isoformat()
 new=copy.deepcopy(pre);new.update(created_utc=now,status='PREREGISTERED_CPU_PREPARED_GPU_NOT_RUN',
  hypothesis='Refreshing only two mismatched real UL conditioning sequences may transfer suppression to deployed histories; same-prefix persistent error remains an explicit unchanged control.',
  primary_control={'protocol':item(prior),'report':'reports/error-token-ul-v9-20261009','run':'runs/2026-10-09_error_token_ul_dpo_v9_01'},
  auxiliary_contexts=item(Q/'auxiliary-contexts.json'),focus_masks=item(Q/'focus-mask.json'),
  auxiliary_objective='Unchanged DPO61 plus alpha0.1 UL on four fixed semantic masks; two separate UL full contexts from frozen v9 rollout, two remain original.',
  actual_comparison='New two-context UL minus frozen original-context UL v9; same DPO61/88order/G750/freshAdam/44steps/7ULtoken exposures, +4 actual double-VJP input tokens; not pure-prefix causality or equal compute.',
  negative_replacement=False,auxiliary_context_replacement=True,changed_UL_ids=changed,
  run='runs/2026-10-09_ul_context_refresh_dpo_01',generation_run='runs/2026-10-09_ul_context_refresh_generation_01',
  report='reports/ul-context-refresh-20261009',result_key='ul_context_refresh61_dpo')
 new['budget'].update(extra_serialized_tokens=full,extra_actual_model_input_tokens=inp,extra_seed_vjp_serialized_tokens=full,
  extra_seed_vjp_actual_model_input_tokens=inp,total_UL_full_serialized_tokens=2*full,total_UL_actual_model_input_tokens=2*inp)
 new['technical_gate']+=['Unchanged full DPO inputs, exactly two separate UL replacements used; previous G750/UL v9 first8 update loss and raw gradient norms replay exactly.']
 new['evidence']=[item(evidence/x) for x in ['plan.json','result.json','independent-audit.json','interpretation.json']]+[item(ROOT/'docs/44-两处真实UL上下文刷新小试.md')]
 new['scientific_parent']=item(prior);new['numerical_repair']['status']='FROZEN_V9_IMPLEMENTATION_REUSED_NOT_A_NEW_NUMERICAL_REPAIR'
 new['semantic_risks']+=['Same-prefix WorldDeadline error may remain; cannot explain it through context mismatch.','Changed complete auxiliary text also changes post-error text and lengths; not equal compute.']
 save(P,new)
 cfg.update(created_utc=now,status=new['status'],hypothesis=new['hypothesis'],scope='POST_TEST_EXPLORATORY_FIXED61_TWO_REAL_UL_CONTEXT_REFRESH',
  loss=new['auxiliary_objective'],budget=new['budget'],focus_masks=new['focus_masks'],auxiliary_contexts=new['auxiliary_contexts'],
  generation_run=new['generation_run'],result_key=new['result_key'],numeric_evidence_directory='reports/ul-context-refresh-queue-20261009/numeric-evidence',
  preregistered_protocol=item(P),technical_probe=new['technical_gate'])
 cfg['arms']['dpo']['run']=new['run'];cfg['evaluation']['primary_contrast']='ul_context_refresh61_dpo minus error_token_ul61_dpo; DPO pair dictionaries unchanged'
 save(E,cfg)
 save(Q/'plan.json',{'utc':now,'protocol':item(P),'execution_config':item(E),'status':'PREPARED_CPU_AUDIT_PENDING','scientific_change':'Two auxiliary full conditioning sequences only',
  'DPO_pairs':61,'updates':44,'exposures':88,'changed_UL_ids':changed,'budget':new['budget'],'new_model_updates':0})
 save(Q/'state.json',{'status':'INPUTS_PREPARED_RUNNER_NOT_IMPLEMENTED','pid':None,'GPU_probes':0,'formal_updates':0})
 (Q/'README_ZH.md').write_text('本次仅刷新两处真实UL条件全文，完整DPO61保持。先读docs/44及plan/state。当前CPU准备，执行器与GPU门槛未完成，禁止称正在训练。主对照旧UL v9；不重新运行旧质量或API。\n')
 print(json.dumps({'status':'REGISTERED_INPUTS_PREPARED','two_changed_UL_contexts':changed,'budget':new['budget'],'protocol_sha':item(P)['sha256']}))
if __name__=='__main__':main()
