"""Read-only independent reconciliation; explicitly does not certify unavailable COMET."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
import math,json,subprocess
from audit_final_relation_sft_20261009 import train
from final_relation_support_20261009 import *
ORIGINAL=REPORT
REPORT=ROOT/'reports/final-relation-sft-evaluation-v2-20261009'
def main():
 t=train();c=read(PROTOCOL);key=c['result_key']
 from transformers import AutoTokenizer

 tok=AutoTokenizer.from_pretrained(c['base_model'],local_files_only=True)
 ctok=AutoTokenizer.from_pretrained('/home/researcher/Models/metrics/xlm-roberta-large-tokenizer',local_files_only=True)
 copies=read(QUEUE/'evaluation-recovery-v2-plan.json')['immutable_dev_copies']
 for f in copies:assert sha(Path(f['path']))==sha(Path(f['copy']))==f['sha256']
 audits=[]
 for split,n in [('dev200',200),('regression300',300)]:
  old=read(OLD_REPORT/f'{split}.comparison.json');rows=read(REPORT/f'{split}.comparison.json');raw=read_jsonl(generation_path('sft',7,split));score=read(REPORT/f'{split}__{key}.scores.json');s=read(REPORT/f'{split}.summary.json')
  assert len(old)==len(rows)==len(raw)==len(score)==n
  verify(read(generation_path('sft',7,split).with_suffix('.complete.json'))['files']);verify(read(REPORT/f'{split}.analysis-manifest.json')['files'])
  lengths=[]
  for a,b,g,v in zip(old,rows,raw,score):
   assert a['segment_id']==b['segment_id']==g['segment_id']==v['segment_id'] and a['group_id']==b['group_id']==g['group_id']
   assert a['source']==b['source'] and a['reference']==b['reference']
   assert tok.decode(g['generated_token_ids'])==g['raw_text'] and len(g['generated_token_ids'])==g['output_tokens'] and g['failure_traceback'] is None
   assert (g['stop_reason']=='eos' and g['stop_token_id'] in [248044,248046]) or (g['stop_reason']=='max_tokens' and len(g['generated_token_ids'])==512 and g['stop_token_id'] is None)
   assert b['translations'][key]==g['raw_text'].strip() and b['COMET'][key]==v['COMET']
   for oldkey,text in a['translations'].items():assert b['translations'][{'sft':'batch2_sft','dpo':'batch2_dpo'}.get(oldkey,oldkey)]==text
   for oldkey,value in a['COMET'].items():assert b['COMET'][{'sft':'batch2_sft','dpo':'batch2_dpo'}.get(oldkey,oldkey)]==value
   lengths.append({k:len(ctok.encode(v,add_special_tokens=True)) for k,v in {'src':b['source'],'ref':b['reference'],'mt':g['raw_text'].strip()}.items()})
  capacity=read(REPORT/f'{split}.capacity.json');assert lengths==capacity['systems'][key]['lengths'] and capacity['effective_limit']==510
  overflow=[dict(segment_id=r['segment_id'],lengths=x) for r,x in zip(rows,lengths) if max(x.values())>510]
  assert overflow==capacity['systems'][key]['overflow']
  if overflow:
   assert all(v['COMET'] is None for v in score) and s['actual_new_COMET_scores']==0 and s['metrics']['COMET'][key] is None
   assert s['diagnostics'][key]['COMET_status']=='WITHHELD_WHOLE_SYSTEM'
   comet=None
  else:
   assert all(math.isfinite(v['COMET']) for v in score);comet=sum(v['COMET'] for v in score)/n
  texts=[r['translations'][key] for r in rows];refs=[r['reference'] for r in rows]
  metric_code="import json,sys;from sacrebleu.metrics import BLEU,CHRF;x=json.load(sys.stdin);print(json.dumps(dict(BLEU=BLEU(tokenize='zh',smooth_method='exp',effective_order=False).corpus_score(x['texts'],[x['refs']]).score,chrF=CHRF(char_order=6,word_order=0,beta=2).corpus_score(x['texts'],[x['refs']]).score)))"
  metric_proc=subprocess.run([str(EVAL),'-c',metric_code],input=json.dumps({'texts':texts,'refs':refs}),text=True,capture_output=True,check=True)
  metrics=dict(COMET=comet,**json.loads(metric_proc.stdout))

  assert all((v is None and s['metrics'][k][key] is None) or (v is not None and abs(v-s['metrics'][k][key])<1e-10) for k,v in metrics.items())
  retained=[dict(segment_id=r['segment_id'],raw_output_tokens=g['output_tokens'],stop_reason=g['stop_reason'],identical_to_G750=r['translations'][key]==r['translations']['G_parent'],full_output_sha256=__import__('hashlib').sha256(g['raw_text'].encode()).hexdigest()) for r,g in zip(rows,raw) if g['stop_reason']!='eos']
  audits.append(dict(split=split,rows=n,metrics=metrics,all_original_tokens_and_score_links=True,all_historical_texts_scores_and_nulls_unchanged=True,caps=len(retained),empty=sum(not t for t in texts),overflow=overflow,retained_capped_outputs=retained))
 decision=read(ORIGINAL/'dev-selection.json');gen=ROOT/c['generation_run']/'inputs/regression300__sft_007.json'
 assert (ORIGINAL/'dev-selection.json').stat().st_mtime_ns<gen.stat().st_mtime_ns and decision['status']=='FROZEN_BEFORE_NEW_REGRESSION_OUTPUTS'
 result=dict(status='PASS',certified_scope='Training accounting, all500 full outputs and score links, dev200 COMET, full500 BLEU/chrF. Regression native COMET is UNAVAILABLE, not repaired or certified complete.',utc=utc(),training=t,splits=audits,total=500,challenge_body_opened=False,new_API_calls=0,new_training_in_recovery=0,independent_confirmation=False,final_round=True)
 save(QUEUE/'full500-independent-audit.json',result,exclusive=True);save(REPORT/'independent-audit.json',result,exclusive=True);print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
