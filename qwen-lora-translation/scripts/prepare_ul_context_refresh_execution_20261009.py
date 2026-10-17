"""Create explicit versioned execution copies, leaving all frozen v9 files intact."""
from pathlib import Path
import ast,json,hashlib
ROOT=Path(__file__).resolve().parents[1];S=ROOT/'scripts';Q=ROOT/'reports/ul-context-refresh-queue-20261009'
mapping={
 'run_error_token_ul_dpo_v9_20261009':'run_ul_context_refresh_dpo_20261009',
 'run_error_token_ul_queue_v9_20261009':'run_ul_context_refresh_queue_20261009',
 'decode_error_token_ul_v9_20261009':'decode_ul_context_refresh_20261009',
 'analyze_error_token_ul_v9_20261009':'analyze_ul_context_refresh_20261009',
 'verify_error_token_ul_v9_20261009':'verify_ul_context_refresh_20261009',
 'audit_error_token_ul_outputs_v9_20261009':'audit_ul_context_refresh_outputs_20261009',
 'audit_error_token_ul_training_v9_20261009':'audit_ul_context_refresh_training_20261009',
 'error_token_ul_native_valid_v9_20261009':'ul_context_refresh_native_valid_20261009',
 'error_token_ul_support_v9_20261009':'ul_context_refresh_support_20261009',
 'error_token_ul_objective_v9_20261009':'ul_context_refresh_objective_20261009'}
def swap(s,a,b):
 assert a in s,a
 return s.replace(a,b)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
records=[]
for old,new in list(mapping.items())[:8]:
 src=S/(old+'.py');dest=S/(new+'.py');assert not dest.exists(),dest
 text=src.read_text()
 for a,b in mapping.items():text=text.replace(a,b)
 text=text.replace('error_token_ul61_dpo','ul_context_refresh61_dpo')
 if old.startswith('run_error_token_ul_dpo'):
  text=swap(text,"assert sum(len(p['rejected_tokens']) for p in exposures if masks[p['segment_id']])==1629\n    assert sum(len(p['rejected_tokens'])-1 for p in exposures if masks[p['segment_id']])==1624", "contexts={r['segment_id']:r for r in read(cfg['auxiliary_contexts']['path'])['rows']}\n    verify([cfg['auxiliary_contexts']])\n    assert sum(len(contexts[p['segment_id']]['conditioning_tokens']) for p in exposures if masks[p['segment_id']])==1631\n    assert sum(len(contexts[p['segment_id']]['conditioning_tokens'])-1 for p in exposures if masks[p['segment_id']])==1626\n    shutil.copyfile(cfg['auxiliary_contexts']['path'],run/'inputs/auxiliary-contexts.json')")
  # Force the first gradient to materialize before building the second probe graph.
  text=swap(text,"        _,identity_grad = nn.value_and_grad", "        mx.eval(dloss,dc,dr,dgrad)\n        _,identity_grad = nn.value_and_grad")
  text=swap(text,"        ce = loss_fn(model,c,p['prefix'])", "        mx.eval(identity_grad)\n        ce = loss_fn(model,c,p['prefix'])")
  text=swap(text,"'extra_focus_full_serialized_tokens':1629", "'extra_focus_full_serialized_tokens':1631")
  text=swap(text,"'total_ul_actual_model_input_tokens':3248", "'total_ul_actual_model_input_tokens':3252")
  text=swap(text,"    last = 0; elapsed = 0.;", "    prior_steps=read_jsonl(ROOT/'runs/2026-10-09_error_token_ul_dpo_v9_01/logs/train_steps.jsonl')\n    prefix_replay=[]\n    last = 0; elapsed = 0.;")
  text=swap(text,"            append(run/'logs/train_steps.jsonl',record)", "            if step<=8:\n                previous=prior_steps[step-1]\n                differences={k:record[k]-previous[k] for k in ['loss','dpo_loss','gradient_norm_before_clip']}\n                if any(differences.values()):\n                    save(run/'outputs/prefix-replay-failure.json',{'step':step,'current':record,'prior':previous,'differences':differences},exclusive=True)\n                assert all(v==0 for v in differences.values()),'First8 unchanged updates differ; recover and stop'\n                prefix_replay.append({'step':step,'differences':differences})\n                if step==8:save(run/'outputs/first-eight-update-parity.json',{'status':'PASS','rows':prefix_replay,'tolerance':0},exclusive=True)\n            append(run/'logs/train_steps.jsonl',record)")
  text=swap(text,"    check_frozen()\n    result =", "    save(run/'outputs/UL-context-use.json',{'status':'PASS','auxiliary_contexts':item(run/'inputs/auxiliary-contexts.json'),'training_records_show_actual_input_hashes':True},exclusive=True)\n    check_frozen()\n    result =")
 if old.startswith('audit_error_token_ul_training'):
  text=swap(text,"    steps=read_jsonl", "    contexts={r['segment_id']:r for r in read(cfg['auxiliary_contexts']['path'])['rows']}\n    assert read(run/'inputs/auxiliary-contexts.json')==read(cfg['auxiliary_contexts']['path'])\n    parity=read(run/'outputs/first-eight-update-parity.json');assert parity['status']=='PASS' and len(parity['rows'])==8\n    assert all(not any(r['differences'].values()) for r in parity['rows'])\n    steps=read_jsonl")
  text=text.replace("len(p['rejected_tokens'])-1", "len(contexts[sid]['conditioning_tokens'])-1").replace("+=len(p['rejected_tokens'])", "+=len(contexts[sid]['conditioning_tokens'])")
  text=text.replace('extra_serialized=1629,extra_model_inputs=1624','extra_serialized=1631,extra_model_inputs=1626').replace('==1624','==1626').replace('==3248','==3252')
  text=swap(text,"                budget['focus_exposures']+=1", "                import hashlib,json\n                context=contexts[sid]\n                assert sample['UL_conditioning_refreshed']==context['refreshed']\n                assert sample['UL_conditioning_tokens_sha256']==hashlib.sha256(json.dumps(context['conditioning_tokens'],separators=(',',':')).encode()).hexdigest()\n                assert sample['UL_conditioning_target_ids']==context['target_token_ids']\n                budget['focus_exposures']+=1")
 if old.startswith('analyze_error_token_ul'):
  text=swap(text,"(key,'span_anchor61_dpo')])", "(key,'span_anchor61_dpo'),(key,'error_token_ul61_dpo')])")
  line=text.index('    quality_not_lower=');tail=text[line:]
  tail=tail.replace("['deployment61_dpo']","['error_token_ul61_dpo']").replace('_minus_deployment61_dpo','_minus_error_token_ul61_dpo')
  text=text[:line]+tail
  text=text.replace('Fixed same61 data and88 order, added masked rejected-token unlikelihood alpha0.1 on four fixed source-grounded errors; extra backward compute.', 'Same DPO61 and88order, exactly two separate auxiliary UL contexts refreshed from genuine v9 greedy; four masks and alpha0.1 retained, +4 actual UL input token passes. Full texts and lengths differ; not pure-prefix causality.')
  text=text.replace('Primary contrast: new unlikelihood61 minus ordinary61','Primary contrast: refreshed-context UL minus frozen original-context UL v9')
 ast.parse(text)
 dest.write_text(text)
 records.append({'source':str(src),'source_sha256':sha(src),'new':str(dest),'new_sha256':sha(dest)})
(Q/'execution-copy-provenance.json').write_text(json.dumps({'files':records,'frozen_files_modified':False,'GPU_runs':0},indent=2)+'\n')
print(json.dumps({'versioned_execution_files':len(records),'GPU_probes':'NOT_RUN'}))
