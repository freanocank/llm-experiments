"""Independent all61 token, separate-UL-input, boundary and execution freeze audit."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
from pathlib import Path
from collections import Counter
import json,hashlib,copy,unicodedata,ast,datetime
from transformers import AutoTokenizer
ROOT=Path(__file__).resolve().parents[1];Q=ROOT/'reports/ul-context-refresh-queue-20261009'
P=ROOT/'configs/ul_context_refresh_20261009.json';E=ROOT/'configs/ul_context_refresh_execution_20261009.json'
def read(p):return json.loads(Path(p).read_text())
def item(p):return {'path':str(p),'sha256':hashlib.sha256(Path(p).read_bytes()).hexdigest(),'bytes':Path(p).stat().st_size}
def save(p,v):
 with Path(p).open('x') as f:f.write(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def verify(files):
 for f in files:assert item(f['path'])['sha256']==f['sha256'],f['path']
def main():
 from error_token_ul_support_v9_20261009 import check_frozen as old_check
 old_check();cfg=read(E);pre=read(P);old=read(ROOT/'configs/error_token_ul_v9_20261009.json')
 files=pre['frozen_data']+[pre[k] for k in ['training_order','source_pairs','focus_masks','auxiliary_contexts']]+pre['evidence']
 verify(files)
 for k in ['initializer','initializer_sha256','base_model','rank','layers','scale','learning_rate','DPO_beta','local_alpha','steps','seed','training_order','source_pairs','reference_cache_source','reference_cache_sha256']:
  assert pre[k]==old[k],k
 assert cfg['budget']==pre['budget'] and cfg['arms']['dpo']['run']==pre['run']
 pairs=read(pre['source_pairs']['path']);byid={r['segment_id']:r for r in pairs};assert len(pairs)==len(byid)==61
 package=ROOT/pre['package'];msgs=[json.loads(x)['messages'] for x in (package/'training/sft/train.jsonl').read_text().splitlines()]
 kw=read(package/'prompt.json')['chat_template_kwargs'];tok=AutoTokenizer.from_pretrained(pre['base_model'],local_files_only=True,trust_remote_code=False)
 for p,msg in zip(pairs,msgs,strict=True):
  prompt=tok.apply_chat_template(msg[:-1],tokenize=True,return_dict=False,add_generation_prompt=True,**kw)
  assert p['prefix']==len(prompt)
  for side,field in [('chosen','project_target'),('rejected','rejected_candidate')]:
   full=tok.apply_chat_template(msg[:-1]+[{'role':'assistant','content':p[field]}],tokenize=True,return_dict=False,add_generation_prompt=False,**kw)
   assert full==p[side+'_tokens'] and full[:p['prefix']]==prompt
 ref=ROOT/pre['reference_cache_source'];assert item(ref)['sha256']==pre['reference_cache_sha256']
 reference=read(ref);assert read(reference['pairs']['path'])==pairs and len(reference['rows'])==61
 assert item(reference['parent']['path'])['sha256']==pre['initializer_sha256']
 contexts=read(pre['auxiliary_contexts']['path'])['rows'];by_context={r['segment_id']:r for r in contexts}
 masks={r['segment_id']:r['mask'] for r in read(pre['focus_masks']['path'])['rows']};assert set(masks)==set(byid)
 prior_masks={r['segment_id']:r for r in read(old['focus_masks']['path'])['rows']}
 original=read(ROOT/'reports/ul-prefix-coverage-20261009/inputs.json')['rows'];lookup={r['segment_id']:r for r in original}
 changed=[]
 for c in contexts:
  sid=c['segment_id'];p=byid[sid];r=lookup[sid];m=prior_masks[sid]
  assert c['original_DPO_tokens']==p['rejected_tokens'] and c['original_DPO_negative']==p['rejected_candidate']
  assert c['source']==p['source'] and c['project_target']==p['project_target'] and c['group_id']==p['group_id']
  assert c['prefix']==p['prefix'] and c['conditioning_tokens'][:p['prefix']]==p['chosen_tokens'][:p['prefix']]
  full=tok.apply_chat_template(r['actual_prompt']['messages']+[{'role':'assistant','content':c['conditioning_text']}],tokenize=False,add_generation_prompt=False,**kw)
  encoded=tok(full,add_special_tokens=False,return_offsets_mapping=True);assert encoded['input_ids']==c['conditioning_tokens']
  body=tok.decode(c['conditioning_tokens'][p['prefix']:],skip_special_tokens=False);assert body==c['conditioning_text']+'<|im_end|>\n'
  start=len(full)-len(body)+body.index(c['core_text']);end=start+len(c['core_text'])
  pos=[i-p['prefix'] for i,(a,b) in enumerate(encoded['offset_mapping']) if a<end and b>start]
  assert pos==c['mask']==masks[sid]
  target=[c['conditioning_tokens'][p['prefix']+i] for i in pos];assert target==c['target_token_ids']==m['target_token_ids']
  if c['refreshed']:
   changed.append(sid);g=r['cached_generation']
   assert c['conditioning_text']==g['raw_text'] and c['cached_generation']==g
   assert c['conditioning_tokens'][p['prefix']:-2]==g['generated_token_ids']
   assert c['conditioning_tokens']!=p['rejected_tokens']
  else:
   assert c['conditioning_tokens']==p['rejected_tokens'] and c['mask']==m['mask'] and c['cached_generation'] is None
 assert sorted(changed)==sorted(pre['changed_UL_ids']) and len(contexts)==4
 assert sum(map(len,masks.values()))==6 and sum(bool(m) for m in masks.values())==4
 order=read(pre['training_order']['path']);assert order['ids']==[p['segment_id'] for p in (pairs*2)[:88]]
 assert order['groups']==[order['ids'][i:i+2] for i in range(0,88,2)]
 exposed=[byid[s] for s in order['ids']];seen=Counter(order['ids'])
 assert sum(p['chosen_target_tokens'] for p in exposed)==7961 and sum(p['rejected_target_tokens'] for p in exposed)==7788
 assert sum(len(c['mask'])*seen[c['segment_id']] for c in contexts)==7
 assert sum(len(c['conditioning_tokens'])*seen[c['segment_id']] for c in contexts)==1631
 assert sum((len(c['conditioning_tokens'])-1)*seen[c['segment_id']] for c in contexts)==1626
 first_changed=next(i for i,g in enumerate(order['groups'],1) if any(s in changed for s in g));assert first_changed==9
 norm=lambda s:' '.join(unicodedata.normalize('NFKC',s).split()).casefold()
 bounds=read(ROOT/'reports/error-token-ul-v2-queue-20261009/boundary-supplement.json');boundaries={}
 for name,info in bounds['checks'].items():
  verify([info['input']]);rr=[json.loads(x) for x in Path(info['input']['path']).read_text().splitlines()]
  ids={x['segment_id'] for x in rr};groups={x.get('group_id',x.get('leakage_group_id')) for x in rr}
  assert None not in groups and not(set(byid)&ids) and not({p['group_id'] for p in pairs}&groups)
  if name!='challenge_identity_only':assert not({norm(p['source']) for p in pairs}&{norm(x['source']) for x in rr})
  boundaries[name]={'rows':len(rr),'ID_overlap':0,'group_overlap':0,'NFKC_source_overlap':0 if name!='challenge_identity_only' else None,'body_opened':name!='challenge_identity_only'}
  files.append(info['input'])
 scripts=sorted(ROOT.glob('scripts/*ul_context_refresh*20261009.py'));assert len(scripts)==13,len(scripts)
 for f in scripts:
  tree=ast.parse(f.read_text(),filename=str(f))
  for n in ast.walk(tree):
   if isinstance(n,ast.ImportFrom) and n.module and ('ul_context_refresh' in n.module or 'error_token_ul' in n.module):assert (ROOT/'scripts'/(n.module+'.py')).exists()
 files+=[item(f) for f in [P,E,Q/'plan.json',Q/'execution-copy-provenance.json',ref,*scripts]]
 old_report=ROOT/'reports/error-token-ul-v9-20261009'
 files += [item(f) for f in old_report.iterdir() if f.name in ['summary.json','independent-audit.json','raw-token-readback.json','dev200.summary.json','regression300.summary.json','dev200.comparison.json','regression300.comparison.json']]
 files.append(item(ROOT/'runs/2026-10-09_error_token_ul_dpo_v9_01/logs/train_steps.jsonl'))
 now=datetime.datetime.now(datetime.timezone.utc).isoformat()
 out={'status':'PASS','utc':now,'all61_full_DPO_dictionaries_and_tokens_unchanged':True,'all4_UL_contexts_and_masks_from_independent_offsets':'PASS',
  'exactly2_UL_contexts_replaced':changed,'all_six_target_token_IDs_unchanged':True,'order88_unchanged':True,'reference61_unchanged':True,
  'budget':cfg['budget'],'first_changed_update':9,'evaluation_isolation':boundaries,'challenge_body_opened':False,
  'inputs':files,'GPU_probes':'NOT_RUN','formal_updates':0,'implementation_static_only':True}
 save(Q/'implementation-cpu-audit.json',out)
 freeze={f['path']:f for f in files+[item(Q/'implementation-cpu-audit.json')]};save(Q/'freeze.json',{'utc':now,'files':list(freeze.values()),'parent_chain':'error_token_ul_support_v9_20261009.check_frozen'})
 from ul_context_refresh_support_20261009 import check_frozen
 check_frozen()
 state=read(Q/'state.json');state.update(status='CPU_IMPLEMENTATION_FROZEN_TECHNICAL_PROBES_PENDING',pid=None,utc=now);(Q/'state.json').write_text(json.dumps(state,indent=2)+'\n')
 print(json.dumps({'status':'CPU_IMPLEMENTATION_FROZEN_TECHNICAL_PROBES_PENDING','files':len(freeze),'new_GPU_probes':0,'formal_updates':0}))
if __name__=='__main__':main()
