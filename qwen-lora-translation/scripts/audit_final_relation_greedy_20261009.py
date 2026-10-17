import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
from final_relation_support_20261009 import *
Q=ROOT/'reports/final-relation-greedy-20261009'
def main():
 p=read(Q/'plan.json');verify(p['inputs']);verify(read(Q/'runtime-inputs.json')['inputs']);verify(read(Q/'generation-complete.json')['files']);check_frozen()
 from transformers import AutoTokenizer
 t=AutoTokenizer.from_pretrained(p['base'],local_files_only=True)
 prompts=read_jsonl(Path(p['prompts']));raw=read_jsonl(Q/'generated-candidates.jsonl');old=read_jsonl(ROOT/'reports/deployment-error-mining-round2-20261008/generated-candidates.jsonl');lookup={(r['segment_id'],r['arm']):r for r in old};new14={r['segment_id'] for r in read_jsonl(PACKAGE/'canonical/train_sft.jsonl')}
 assert len(raw)==len(prompts)==27 and not new14.intersection(r['segment_id'] for r in raw)
 rows=[]
 for x,g in zip(prompts,raw):
  assert t.apply_chat_template(x['messages'],tokenize=True,return_dict=False,add_generation_prompt=True,**p['chat_template_kwargs'])==x['tokens']
  assert x['segment_id']==g['segment_id'] and x['group_id']==g['group_id']
  outs={a:lookup[(x['segment_id'],a)] for a in ['G_parent','batch2_dpo']};outs['relation14_sft']=g
  for a,v in outs.items():
   assert v['group_id']==x['group_id'] and t.decode(v['generated_token_ids'],skip_special_tokens=False)==v['raw_text'] and v['output_tokens']==len(v['generated_token_ids'])
   assert v['failure_traceback'] is None and v['stop_reason']=='eos' and v['stop_token_id'] in [248044,248046]
  rows.append(dict(segment_id=x['segment_id'],group_id=x['group_id'],source=x['source'],reference=x['project_target'],selected8=x['segment_id'] in p['selected_new8'],outputs=outs))
 save(Q/'comparison.json',dict(rows=rows),exclusive=True)
 d=Q/'read-batches';d.mkdir()
 for b in range(0,len(rows),3):
  lines=[]
  for i,r in enumerate(rows[b:b+3],b+1):
   lines += [f"{i}. {r['segment_id']} TARGET8={r['selected8']}",'SOURCE: '+r['source'],'REFERENCE: '+r['reference']]+[a+': '+v['raw_text'] for a,v in r['outputs'].items()]
  (d/f'{b//3+1:02}.txt').write_text('\n'.join(lines)+'\n')
 save(Q/'independent-token-audit.json',dict(status='PASS_ALL27_PROMPTS_AND81_FULL_OUTPUTS',new27=27,cached54=54,rows=27,new14_overlap=0,challenge_opened=False,optimizer_updates=0,COMET_calls=0,API_calls=0,sources=[item(Q/'comparison.json'),item(Q/'generated-candidates.jsonl')]),exclusive=True)
 print('PASS27_SEMANTIC_REVIEW_PENDING')
if __name__=='__main__':main()
