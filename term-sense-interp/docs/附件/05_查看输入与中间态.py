"""默认读取已有教学记录；--capture 才加载本地0.5B做一次CPU前向，不训练、不生成整句。"""
from pathlib import Path
import argparse, json, hashlib, datetime, sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts'))
from _readout import resolve_model_path
OUT=ROOT/'results/documentation_20260917'
RECORD=OUT/'hidden_state_demo.json'

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def show(d):
 print('教学观测：本地Qwen2.5-0.5B，CPU float32，一条输入的一次前向；不是正式7B/14B结果')
 print(f"输入：{d['term']} / {d['condition']}，{d['prompt_token_count']}个token")
 print(f"模型：{d['num_hidden_layers']}个block，每个位置{d['hidden_size']}个数")
 print('输入末尾的token（位置从0开始）：')
 for r in d['tail_tokens']:print(f"  {r['position']:3d}  编号={r['token_id']:6d}  文本={r['text']!r}")
 for r in d['observations']:
  print(f"第{r['completed_blocks']}个block输出：形状={r['shape']}；末位置前6维={[round(x,5) for x in r['answer_position_first6']]}")
 print(f"最终分数表形状：{d['logits_shape']}；最大分数对应下一个token={d['top1_token']!r}")
 print('这些层内数字可以抓取；六个维度不能直接解释成六种语义，也不是文字思考过程。')

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--capture',action='store_true');args=ap.parse_args()
 if not args.capture:
  if not RECORD.exists():raise SystemExit('教学记录尚不存在；可在项目环境运行本脚本 --capture。')
  show(json.loads(RECORD.read_text()));return
 import torch,transformers
 from transformers import AutoModelForCausalLM,AutoTokenizer
 modelpath=Path(resolve_model_path('Qwen2.5-0.5B'))
 config=json.loads((modelpath/'config.json').read_text())
 tok=AutoTokenizer.from_pretrained(modelpath,local_files_only=True)
 ds=ROOT/'data/processed/dataset.jsonl'
 rec=next(r for r in map(json.loads,ds.open()) if r['term']=='ace' and r['condition']=='cond2_gaming')
 inputs=tok(rec['prompt'],return_tensors='pt',add_special_tokens=False)
 ids=inputs['input_ids'][0].tolist()
 model=AutoModelForCausalLM.from_pretrained(modelpath,dtype=torch.float32,local_files_only=True,low_cpu_mem_usage=True).eval()
 observations=[];handles=[]
 def makehook(i):
  def hook(module,inputs,output):
   hs=output[0] if isinstance(output,tuple) else output
   assert torch.isfinite(hs).all()
   observations.append({'completed_blocks':i+1,'shape':list(hs.shape),'position':len(ids)-1,'answer_position_first6':hs[0,-1,:6].detach().cpu().tolist()})
  return hook
 chosen=[0,config['num_hidden_layers']//2,config['num_hidden_layers']-1]
 for i in chosen:handles.append(model.model.layers[i].register_forward_hook(makehook(i)))
 try:
  with torch.no_grad():out=model(**inputs,use_cache=False)
 finally:
  for h in handles:h.remove()
 top=int(out.logits[0,-1].argmax())
 d={'kind':'teaching observation; separate from formal results','captured_at':datetime.datetime.now().astimezone().isoformat(),'term':rec['term'],'condition':rec['condition'],'prompt':rec['prompt'],'prompt_token_count':len(ids),'num_hidden_layers':config['num_hidden_layers'],'hidden_size':config['hidden_size'],'observations':observations,'tail_tokens':[{'position':i,'token_id':ids[i],'text':tok.decode([ids[i]])} for i in range(len(ids)-12,len(ids))],'logits_shape':list(out.logits.shape),'top1_token_id':top,'top1_token':tok.decode([top]),'identity':{'model_path':str(modelpath),'dtype':'float32','device':'cpu','torch':torch.__version__,'transformers':transformers.__version__,'dataset_sha256':digest(ds),'prompt_sha256':hashlib.sha256(rec['prompt'].encode()).hexdigest(),'script_sha256':digest(Path(__file__)),'config_tokenizer_sha256':{p.name:digest(p) for p in [modelpath/'config.json',modelpath/'tokenizer.json',modelpath/'tokenizer_config.json']},'weights_size_mtime':{p.name:[p.stat().st_size,p.stat().st_mtime_ns] for p in modelpath.glob('*.safetensors')},'full_weight_hash_checked':False}}
 assert len(observations)==3 and all(r['shape']==[1,len(ids),config['hidden_size']] for r in observations)
 RECORD.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');(OUT/'ace_full_prompt.txt').write_text(rec['prompt'])
 show(d)
if __name__=='__main__':main()
