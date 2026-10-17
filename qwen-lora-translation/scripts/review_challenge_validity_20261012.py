"""Read-only secondary validity analysis; frozen official scores are never changed."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import mean,median,stdev
import hashlib,json,datetime,sys,re,unicodedata
ROOT=Path(__file__).resolve().parents[1];Q=ROOT/'reports/challenge100-validity-review-20261012';R=ROOT/'reports/challenge100-20261012';RUN=ROOT/'runs/2026-10-12_challenge100_01'
def read(p):return json.loads(p.read_text())
def lines(p):return [json.loads(s) for s in p.read_text().splitlines() if s.strip()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',s)).strip().casefold()
def main():
 Q.mkdir(exist_ok=True);ds=[f'DS_{i:02}' for i in range(1,11)];keys=['base','sft','seed44']+ds
 canonical=lines(ROOT/'data/prepared/ek2-real-v0.1/canonical/challenge.jsonl');comparison=read(R/'comparison.local.json');official=read(R/'summary.json')
 from sacrebleu.metrics import BLEU,CHRF
 b=BLEU(tokenize='zh',smooth_method='exp',effective_order=False);c=CHRF(char_order=6,word_order=0,beta=2)
 metrics={};outputs={};scores={};errors=[]
 for k in keys:
  outputs[k]=lines(RUN/f'outputs/{k}.jsonl');scores[k]=lines(R/f'{k}.scores.jsonl')
  assert len(outputs[k])==len(scores[k])==len(canonical)==100
  for source,out,score,joined in zip(canonical,outputs[k],scores[k],comparison):
   assert source['segment_id']==out['segment_id']==score['segment_id']==joined['segment_id']
   assert source['source']==joined['source'] and source['target']==joined['reference']
   assert out['raw_text'].strip()==joined['translations'][k] and score['COMET']==joined['COMET'][k]
  h=[x['raw_text'].strip() for x in outputs[k]];ref=[[x['target'] for x in canonical]]
  metrics[k]={'COMET':mean(x['COMET'] for x in scores[k]),'BLEU':b.corpus_score(h,ref).score,'chrF':c.corpus_score(h,ref).score}
  for m,v in metrics[k].items():assert abs(v-official['metrics'][m][k])<1e-12,(k,m,v)
 delta=[scores['seed44'][i]['COMET']-mean(scores[k][i]['COMET'] for k in ds) for i in range(100)]
 order=sorted(range(100),key=lambda i:delta[i],reverse=True)
 influence={'delta_mean':mean(delta),'delta_median':median(delta),'positive':sum(x>0 for x in delta),'negative':sum(x<0 for x in delta),'equal':sum(x==0 for x in delta),'top_omission_diagnostics_not_replacement_metrics':{str(n):{'remaining_n':100-n,'remaining_mean_COMET_delta':mean(delta[i] for i in order[n:]),'omitted_contribution_fraction':sum(delta[i] for i in order[:n])/sum(delta)} for n in [1,3,5,10,20]},'two_sided_trim10_mean_delta':mean(sorted(delta)[10:90])}
 group=defaultdict(list)
 for i,x in enumerate(canonical):group[x['leakage_group_id']].append(i)
 leave=[]
 for g,ix in group.items():
  remain=[i for i in range(100) if i not in ix];leave.append({'group':g,'excluded_n':len(ix),'COMET_delta':mean(delta[i] for i in remain)})
 influence['leave_one_group_out']=leave;influence['leave_one_group_COMET_delta_range']=[min(x['COMET_delta'] for x in leave),max(x['COMET_delta'] for x in leave)]
 influence['equal_weight_group_mean_COMET_delta']=mean(mean(delta[i] for i in ix) for ix in group.values())
 per_module=[]
 for module in sorted({x['module'] for x in canonical}):
  ix=[i for i,x in enumerate(canonical) if x['module']==module];per_module.append({'module':module,'n':len(ix),'COMET_delta':mean(delta[i] for i in ix)})
 profiles={}
 paths={k:ROOT/f'data/prepared/ek2-real-v0.1/canonical/{k}.jsonl' for k in ['challenge','test','valid']}
 paths['expanded_sft']=ROOT/'data/prepared/ek2-expanded-sft-v2-lore-ui/canonical/train_sft.jsonl'
 for k,p in paths.items():
  rr=lines(p);profiles[k]={'n':len(rr),'groups':len({x['leakage_group_id'] for x in rr}),'complexity':dict(Counter(x['annotation']['source_complexity'] for x in rr)),'module':dict(Counter(x['module'] for x in rr)),'strata':dict(Counter(x['annotation']['stratum'] for x in rr)),'source_word_median':median(x['annotation']['source_words'] for x in rr),'source_word_mean':mean(x['annotation']['source_words'] for x in rr),'words_over80':sum(x['annotation']['source_words']>=80 for x in rr)}
 # Target overlap is diagnostic only: common terminology, templates and reuse are legitimate.
 actual_train=lines(paths['expanded_sft'])+lines(ROOT/'data/prepared/ek2-real-v0.1/canonical/train_grpo.jsonl')
 target_index=defaultdict(list)
 for x in actual_train:target_index[norm(x['target'])].append(x['segment_id'])
 exact_targets=[{'index':i+1,'segment_id':x['segment_id'],'key':x['key'],'target':x['target'],'matching_training_ids':target_index[norm(x['target'])]} for i,x in enumerate(canonical) if norm(x['target']) in target_index]
 repetition={'same_all10':sum(len({outputs[k][i]['raw_text'].strip() for k in ds})==1 for i in range(100)),'unique_outputs_by_entry':[len({outputs[k][i]['raw_text'].strip() for k in ds}) for i in range(100)],'DS_round_deltas':{k:{m:metrics['seed44'][m]-metrics[k][m] for m in ['COMET','BLEU','chrF']} for k in ds}}
 sources=[R/'summary.json',R/'comparison.local.json',*paths.values(),ROOT/'scripts/prepare_real_corpus.py']
 out={'status':'RAW_OUTPUTS_AND1300_SCORE_LINKS_RECONCILED_39_METRICS_RECALCULATED','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'official_scores_changed':False,'neural_rescoring':False,'api_calls':0,'training_updates':0,'metrics':metrics,'influence':influence,'per_module':per_module,'profiles':profiles,'training_exact_reference_overlap':exact_targets,'repeat_behavior':repetition,'sources':[{'path':str(p),'sha256':sha(p)} for p in sources]}
 write(Q/'quantitative-audit.json',out)
 for start in range(0,100,10):
  block=[]
  for i in range(start,start+10):
   x=comparison[i];block += [f'[{i+1:03}] {x["key"]} | {x["module"]} | delta={delta[i]:+.6f}',f'SOURCE: {x["source"]}',f'REFERENCE: {x["reference"]}',f'SEED44: {x["translations"]["seed44"]}',f'DS01: {x["translations"]["DS_01"]}','']
  (Q/f'read-{start+1:03}-{start+10:03}.txt').write_text('\n'.join(block))
 print(json.dumps({'status':out['status'],'influence':{k:v for k,v in influence.items() if k!='leave_one_group_out'},'profiles':profiles,'exact_target_overlap_count':len(exact_targets)},ensure_ascii=False))
if __name__=='__main__':main()
