"""Replay the exact 256 held-out dsh messages/tools in one Qwen2.5 model.
No sampling, no game calls, no API. The 4B run is read by verify_replica04.py.
"""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',
                  TOKENIZERS_PARALLELISM='false',HF_HUB_DISABLE_PROGRESS_BARS='1')
import argparse
from datetime import datetime,timezone
import hashlib
import json
import platform
from pathlib import Path
import time

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs'
SPECS={'1.5B':('1p5b','float32',1536),'7B':('7b','bfloat16',3584)}
NATIVE='<tool_call>\n{"name": "propose_action", "arguments": {"direction": "'
SUFFIX='"}}\n</tool_call><|im_end|>\n'
PREFIX=[151657,198,4913,606,788,330,2674,960,7931,497,330,16370,788,5212,19071,788,330]
TOKENS={'north':61895,'east':60501,'south':66484,'west':11039}
KEYS=('id','family','condition','goal','optimal','grid','messages','tools')
PINS={'1.5B':{
  'model.safetensors':'dd924a11b4c220f385b51ffa522daea7c9f3d850e31b162bb5661df483c6d3ee',
  'config.json':'98d2ff8cc47488d08a2b0b3acf4eb99ef210779b42bd48605f6b8e36acdbf670'},
 '7B':{
  'model-00001-of-00004.safetensors':'a1333e6293854747c481288ea83b348226af178dd565c49b6f9495ba1966aba7',
  'model-00002-of-00004.safetensors':'f5d25a2772cb825164a2a2c0fb6d51a87e282abf21e4dd75bc5cfb3cd0ea6185',
  'model-00003-of-00004.safetensors':'8efdec4c1bc12317ae1a38dc42b595ce777738a64deea3fcb8a0a91381bcdfd5',
  'model-00004-of-00004.safetensors':'1a72d403cdf0c1ec3cb7f289f17b394a01e64394c2e9b3c0f94dbce3faf879bd',
  'config.json':'7463bb0ea78315365e6c6b74de4e73bbcc8359dfb0c5a737584e077d42c0b03c'}}
for pins in PINS.values():
    pins.update({'tokenizer.json':'c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539',
                 'tokenizer_config.json':'5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3b3febbbfabf22f359583'})

def now():
    return datetime.now(timezone.utc).isoformat()

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def lines(path):
    return [json.loads(t) for t in path.read_text().splitlines()]

def write(p,obj):
    with p.open('x') as fp:
        print(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2),file=fp)

def paths(tag):
    if tag=='4B':return OUT/'transfer.jsonl',OUT/'states.npz',None,OUT/'replicate_4b_summary.json'
    stem='replica04_'+SPECS[tag][0]
    return tuple(OUT/(stem+s) for s in ('.jsonl','_vectors.npz','_meta.json','_summary.json'))

def model_dir(tag):
    return Path(os.getenv('LOCAL_MODEL_ROOT',Path.home()/'Models'))/'local'/f'Qwen2.5-{tag}-Instruct'

def local_files(tag):
    path=model_dir(tag)
    h={p.name:sha(p) for p in sorted(path.iterdir()) if p.is_file() and
       (p.suffix in ('.json','.safetensors') or p.name=='merges.txt')}
    assert all(h[k]==v for k,v in PINS[tag].items())
    return h

def tokenize(t,q):
    msgs=q['messages']
    tools=q['tools']
    assert [m['role'] for m in msgs]==['system','user']
    assert [tool['function']['name'] for tool in tools]==['propose_action']
    def template(messages,add):
        return t.apply_chat_template(messages,tools=tools,tokenize=False,add_generation_prompt=add)
    def enc(s):return t.encode(s,add_special_tokens=False)
    prompt=template(msgs,True)
    user=enc(prompt)
    ids=enc(prompt+NATIVE)
    assert ids==user+PREFIX and t.decode(ids,skip_special_tokens=False)==prompt+NATIVE
    assert user==t.apply_chat_template(msgs,tools=tools,tokenize=True,add_generation_prompt=True,return_dict=False)
    for d,token in TOKENS.items():
        tc={'type':'function','function':dict(name='propose_action',arguments={'direction':d})}
        full=template(msgs+[dict(role='assistant',content='',tool_calls=[tc])],False)
        assert full==prompt+NATIVE+d+SUFFIX
        assert enc(d)==[token] and enc(full)[:len(ids)+1]==ids+[token]
    return dict(**{k:q[k] for k in KEYS},rendered=prompt,prefix=NATIVE,input_ids=ids,
                prefix_ids=PREFIX,prompt_length=len(user),candidate_ids=TOKENS)

def run(tag):
    import torch
    import transformers
    import jinja2
    import tokenizers
    import numpy as np
    def source():
        cases=lines(OUT/'transfer.jsonl')
        assert len(cases)==256
        return sorted(cases,key=lambda r:r['id'])
    data,archive,meta,summary=paths(tag)
    assert not any(x.exists() for x in (data,archive,meta,summary))
    start=time.monotonic()
    began=now()
    cases=source()
    test_hash=sha(OUT/'transfer.jsonl')
    machine=model_dir(tag)
    assert torch.backends.mps.is_available()
    torch.set_num_threads(4)
    hashes=local_files(tag)
    dtype_name,width=SPECS[tag][1:]
    dtype=getattr(torch,dtype_name)
    tok=transformers.AutoTokenizer.from_pretrained(machine,local_files_only=True,trust_remote_code=False)
    rows=[tokenize(tok,q) for q in cases]
    print(now(),tag,len(rows),'verified native tool templates',flush=True)
    model=transformers.AutoModelForCausalLM.from_pretrained(machine,local_files_only=True,
                trust_remote_code=False,dtype=dtype,attn_implementation='sdpa').to('mps').eval()
    assert len(model.model.layers)==28 and model.dtype==dtype
    captures=[]
    vectors={}
    def hook(block,args,z):
        assert z.dtype==dtype and z.shape==(1,len(row['input_ids']),width)
        captures.append(z[0,-1].contiguous())
    listener=model.model.layers[20].register_forward_hook(hook)
    t=time.monotonic()
    try:
        with torch.inference_mode(),data.open('x') as out:
            for n,row in enumerate(rows,1):
                x=torch.tensor([row['input_ids']],device='mps')
                z=model(x,use_cache=False,logits_to_keep=1).logits[0,-1].float().cpu()
                assert torch.isfinite(z).all() and len(captures)==1
                v=captures.pop().cpu()
                assert torch.isfinite(v.float()).all()
                # Preserve raw BF16 bit patterns. The 1.5B vectors are native float32.
                raw=(v.view(torch.int16).numpy().view('<u2') if dtype_name=='bfloat16'
                     else v.numpy().astype('<f4',copy=False)).copy()
                k=row['id']+'_L21'
                assert k not in vectors
                vectors[k]=raw
                logits={d:z[j].item() for d,j in TOKENS.items()}
                choice=min(TOKENS,key=lambda d:(-logits[d],TOKENS[d]))
                best=int(z.argmax())
                row.update(logits=logits,action=choice,top_id=best,top_logit=z[best].item(),
                           captures={k:hashlib.sha256(raw.tobytes()).hexdigest()})
                print(json.dumps(row,allow_nan=False,ensure_ascii=False,separators=(',',':')),file=out,flush=True)
                if n%16==0: print(now(),tag,n,'of 256',round(time.monotonic()-t,2),flush=True)
    finally:
        listener.remove()
    duration=time.monotonic()-t
    assert sha(OUT/'transfer.jsonl')==test_hash and len(vectors)==256
    with archive.open('xb') as f:np.savez(f,**vectors)
    write(meta,dict(model=f'Qwen/Qwen2.5-{tag}-Instruct',revision=None,local_sha256=hashes,
          started_utc=began,ended_utc=now(),forward_seconds=duration,elapsed_seconds=time.monotonic()-start,
          runtime=dict(python=platform.python_version(),platform=platform.platform(),
                       torch=torch.__version__,transformers=transformers.__version__,
                       jinja2=jinja2.__version__,tokenizers=tokenizers.__version__,numpy=np.__version__,
                       device='MPS',dtype=dtype_name,attention='sdpa',batch=1,padding=False,use_cache=False),
          command=f'../../../term-sense-interp/.venv/bin/python -B inputs/replica04.py {tag}',
          residual='Output of block 21/28 after the 17th forced tool token, before first direction token O18.',
          vector_dtype=vectors[k].dtype.str,vector_width=width,
          sha256={path.name:sha(path) for path in (data,archive,OUT/'transfer.jsonl',Path(__file__))}))
    print(now(),tag,'complete',flush=True)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('tag',choices=list(SPECS))
    run(parser.parse_args().tag)
