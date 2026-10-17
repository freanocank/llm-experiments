"""Link audited argmax changes to full captured texts. No new model inference."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/generation-precision-path-20261009'
def read(p):return json.loads(Path(p).read_text())
def main():
 p=read(OUT/'plan.json');a=read(OUT/'independent-audit-v2.json');assert a['status']=='PASS'
 from transformers import AutoTokenizer
 tok=AutoTokenizer.from_pretrained(p['base'],local_files_only=True,trust_remote_code=False)
 rows=[];pages=[]
 for i,r in enumerate(read(OUT/'inputs.json')['rows'],1):
  row={'segment_id':r['segment_id'],'source':r['source'],'reference':r['project_target'],'captured_translation':r['cached_generation']['raw_text'],'conditions':[]}
  text=[f"{i}. {r['segment_id']}",f"SOURCE: {r['source']}",f"PROJECT: {r['project_target']}",f"CAPTURED: {r['cached_generation']['raw_text']}"]
  for c in p['conditions']:
   v=read(OUT/c['key']/(r['segment_id']+'.json'));changes=[]
   for x in v['positions']:
    if x['captured_argmax_matches']:continue
    j=x['position'];before=v['forced_token_ids'][:j]
    change={**x,'original_token_text':tok.decode([x['captured_token_id']],skip_special_tokens=False),'alternative_argmax_token_text':tok.decode([x['argmax_token_id']],skip_special_tokens=False),'complete_fixed_prefix':tok.decode(before,skip_special_tokens=False),'prefix_with_original_token':tok.decode(before+[x['captured_token_id']],skip_special_tokens=False),'prefix_with_argmax_token':tok.decode(before+[x['argmax_token_id']],skip_special_tokens=False)}
    changes.append(change)
   row['conditions'].append({'key':c['key'],'changes':changes,'first_change':v['first_argmax_disagreement']})
   text.append(c['key']+': '+str(len(changes))+' changed positions')
   for x in changes:text.append(f"  pos{x['position']} {x['original_token_text']!r} -> {x['alternative_argmax_token_text']!r}; original rank {x['captured_token_rank']}; top2margin {x['top2_logit_margin']:.8f}; SAME captured prefix tail: {x['complete_fixed_prefix'][-70:]!r}")
  rows.append(row);pages.append('\n'.join(text))
 with (OUT/'review-inputs.json').open('x') as f:json.dump({'audit_sha256':hashlib.sha256((OUT/'independent-audit-v2.json').read_bytes()).hexdigest(),'rows':rows},f,ensure_ascii=False,indent=2)
 (OUT/'fulltext-review.txt').write_text('\n\n'.join(pages)+'\n')
 print('\n\n'.join(pages))
if __name__=='__main__':main()
