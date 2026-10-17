"""Full 27-by-four text comparison, no semantic labels or metric calls."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1];Q=ROOT/'reports/precision-free-generation-20261009'
def read(p):return json.loads(Path(p).read_text())
def lines(p):return [json.loads(x) for x in Path(p).read_text().splitlines()]
def main():
 plan=read(Q/'plan.json');audit=read(Q/'independent-token-audit.json');assert audit['status']=='PASS_FULL_TOKENS_SEMANTIC_REVIEW_PENDING'
 inputs=read(Q/'inputs.json');by_key={plan['cached_condition_key']:{x['segment_id']:x for x in inputs['baseline']}}
 for k in plan['new_condition_keys']:by_key[k]={x['segment_id']:x for x in lines(Q/k/'generated-candidates.jsonl')}
 records=[];pages=[]
 for index,p in enumerate(inputs['prompts'],1):
  sid=p['segment_id'];outputs={k:by_key[k][sid] for k in by_key}
  r={'segment_id':sid,'group_id':p['group_id'],'source':p['source'],'reference':p['project_target'],'selected_target8':sid in plan['selected_new8'],'outputs':outputs}
  records.append(r);text=[f'{index}. {sid}','SOURCE: '+p['source'],'PROJECT: '+p['project_target']]
  for k,x in outputs.items():text.extend([f'{k} [{x["stop_reason"]}; {x["output_tokens"]}tokens]',x['raw_text']])
  pages.append('\n'.join(text))
 assert len(records)==27
 with (Q/'comparison.json').open('x') as f:json.dump({'scope':'TRAINING_SIDE_FULL_GENERATION_DIAGNOSTIC','audit_sha256':hashlib.sha256((Q/'independent-token-audit.json').read_bytes()).hexdigest(),'rows':records},f,ensure_ascii=False,indent=2);f.write('\n')
 out=Q/'fulltext-review-batches';out.mkdir(exist_ok=False)
 for i in range(0,27,3):(out/f'{i//3+1:02d}.txt').write_text('\n\n'.join(pages[i:i+3])+'\n')
 print('FULL27_FOUR_CONDITIONS_PREPARED_NOT_SEMANTICALLY_REVIEWED')
if __name__=='__main__':main()
