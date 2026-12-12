"""Development only: verify single-example readout under the original attention graph."""
from pathlib import Path
import torch, json, time, os
from transformers import AutoTokenizer, AutoModelForCausalLM
torch.set_num_threads(4)
src=Path(__file__).resolve().parent.parent/'support_input_paths_20261016/runs/qwen7b_base_plain/records.jsonl'
rows={r['record_id']:r for r in map(json.loads,src.open())}
base=Path(os.getenv('LOCAL_MODEL_ROOT',str(Path.home()/'Models')))/'huggingface/hub'
path=base/'models--Qwen--Qwen2.5-7B/snapshots/d149729398750b98c0af14eb82c78cfe92750796'
tok=AutoTokenizer.from_pretrained(path, local_files_only=True)
m=AutoModelForCausalLM.from_pretrained(path,dtype=torch.bfloat16,attn_implementation='sdpa',local_files_only=True).to('mps').eval()
with torch.inference_mode():
 for mode in ['neutral','demos_to_sentence']:
  pair=[rows[k+'__'+mode] for k in 'AB']
  for n in (1,2,8):
   rlist=(pair*4)[:n] if n>1 else pair[:1]
   ids=torch.tensor([r['prompt_token_ids'] for r in rlist],device='mps')
   mask=torch.ones((177,177),dtype=torch.bool).tril()
   if mode!='neutral':mask[159:170,17:159]=False
   t=time.time()
   out=m(input_ids=ids,attention_mask=mask[None,None].expand(n,1,-1,-1).contiguous().to('mps'),use_cache=True,logits_to_keep=1)
   z=out.logits[:,0,:].float().cpu()
   print(json.dumps(dict(mode=mode,batch=n,seconds=time.time()-t,margin=(z[:,104650]-z[:,100143]).tolist(),expected=[r['first']['margin'] for r in rlist],predicted=[tok.decode([x]) for x in z.argmax(-1).tolist()]),ensure_ascii=False),flush=True)
