"""Exploratory 06 local agent replication. Template and model pins from Study 04."""
from decision import I,O,fixtures,prompt,lock,Harness,C,SCHEMA,SYSTEM,write as log_line
import sys
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',
                  TOKENIZERS_PARALLELISM='false',HF_HUB_DISABLE_PROGRESS_BARS='1')
import subprocess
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
KEYS=('messages','tools')
PINS={
  "1.5B": {
    "config.json": "98d2ff8cc47488d08a2b0b3acf4eb99ef210779b42bd48605f6b8e36acdbf670",
    "configuration.json": "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a",
    "generation_config.json": "e558847a8b4402616f1273797b015104dc266fe4b520056fca88823ba8f8ebe6",
    "merges.txt": "599bab54075088774b1733fde865d5bd747cbcc7a547c5bc12610e874e26f5e3",
    "model.safetensors": "dd924a11b4c220f385b51ffa522daea7c9f3d850e31b162bb5661df483c6d3ee",
    "tokenizer.json": "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539",
    "tokenizer_config.json": "5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3b3febbbfabf22f359583",
    "vocab.json": "ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910"
  },
  "7B": {
    "config.json": "7463bb0ea78315365e6c6b74de4e73bbcc8359dfb0c5a737584e077d42c0b03c",
    "configuration.json": "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a",
    "generation_config.json": "3a8f9087e486054c8a4a08dae2e5a3ba62e23da212b5b8c08bc42cb983c3459f",
    "merges.txt": "599bab54075088774b1733fde865d5bd747cbcc7a547c5bc12610e874e26f5e3",
    "model-00001-of-00004.safetensors": "a1333e6293854747c481288ea83b348226af178dd565c49b6f9495ba1966aba7",
    "model-00002-of-00004.safetensors": "f5d25a2772cb825164a2a2c0fb6d51a87e282abf21e4dd75bc5cfb3cd0ea6185",
    "model-00003-of-00004.safetensors": "8efdec4c1bc12317ae1a38dc42b595ce777738a64deea3fcb8a0a91381bcdfd5",
    "model-00004-of-00004.safetensors": "1a72d403cdf0c1ec3cb7f289f17b394a01e64394c2e9b3c0f94dbce3faf879bd",
    "model.safetensors.index.json": "624bf7c47cd12468fdc16e38a47cf4f19e0415b859a223ba3c027eed2f0e1028",
    "tokenizer.json": "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539",
    "tokenizer_config.json": "5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3b3febbbfabf22f359583",
    "vocab.json": "ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910"
  }
}

def now():
    return datetime.now(timezone.utc).isoformat()

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def lines(path):
    return [json.loads(t) for t in path.read_text().splitlines()]

def write(p,obj):
    with p.open('x') as fp:
        print(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2),file=fp)

def model_dir(tag):
    return Path(os.getenv('LOCAL_MODEL_ROOT',Path.home()/'Models'))/'local'/f'Qwen2.5-{tag}-Instruct'

def local_files(tag):
    path=model_dir(tag)
    h={p.name:sha(p) for p in sorted(path.iterdir()) if p.is_file() and
       (p.suffix in ('.json','.safetensors') or p.name=='merges.txt')}
    assert h==PINS[tag]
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

CONDS=('tight','slack','oracle_tight','oracle_slack')
LOCK=OUT/'replica_lock.json'
def model_id(tag):
    return f'Qwen/Qwen2.5-{tag}-Instruct'
def paths(tag):
    return OUT/f'replica_{SPECS[tag][0]}.jsonl',OUT/f'replica_{SPECS[tag][0]}_meta.json'
def qargs(q):
    return dict(messages=[dict(role='system',content=SYSTEM),dict(role='user',content=q)],
                tools=[dict(type='function',function=SCHEMA)])
def jobs():
    rows=fixtures()[:32]
    for n,t in enumerate(rows):
        j=n%len(CONDS)
        for a in CONDS[j:]+CONDS[:j]:
            yield t['id'],a,prompt(t,a)
def frozen(new=False):
    lock()
    refs=[I/'replica_plan.md',I/'replica06.py',I/'decision.py',I/'dsh.mjs',I/'policy.py',I/'config.json',
          O/'wild_seeds.json',O/'decision_lock.json']
    spec=dict(files={p.name:sha(p) for p in refs},models={model_id(t):PINS[t] for t in SPECS},
              prompts=[dict(id=i,condition=a,sha256=hashlib.sha256(q.encode()).hexdigest()) for i,a,q in jobs()])
    if new:
        assert not any(p.exists() for t in SPECS for p in paths(t))
        write(LOCK,dict(utc=now(),inputs=spec))
    assert json.loads(LOCK.read_bytes())['inputs']==spec
def check_one(tag,job,row,tok=None):
    i,a,q=job
    assert (row['id'],row['condition'],row['model'])==(i,a,model_id(tag))
    assert qargs(q)=={k:row[k] for k in KEYS}
    assert row['prefix_ids']==PREFIX and row['candidate_ids']==TOKENS and row['prefix']==NATIVE
    assert row['input_ids'][row['prompt_length']:]==PREFIX and q in row['rendered']
    assert set(row['logits'])==set(TOKENS)
    d=min(TOKENS,key=lambda d:(-row['logits'][d],TOKENS[d]))
    assert row['action']==d
    assert row['agent']=={'type':'result','requested':1,'actions':[d]}
    if tok is not None:
        for k,v in tokenize(tok,qargs(q)).items():assert v==row[k],(i,a,k)
def tok_for(tag):
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(model_dir(tag),local_files_only=True,trust_remote_code=False)
def run(tag):
    frozen()
    import torch,transformers,jinja2,numpy,tokenizers
    assert torch.backends.mps.is_available()
    torch.set_num_threads(3)
    data,meta=paths(tag)
    assert not meta.exists()
    begin=now()
    print(begin,tag,'verifying weights',flush=True)
    hashes=local_files(tag)
    tok=tok_for(tag)
    requests=list(jobs())
    rows=lines(data) if data.exists() else []
    assert len(rows)<=len(requests)==128
    for job,row in zip(requests,rows):check_one(tag,job,row,tok)
    print(now(),tag,'templates',len(requests),'already complete',len(rows),flush=True)
    dtype_name=SPECS[tag][1]
    dtype=getattr(torch,dtype_name)
    model=transformers.AutoModelForCausalLM.from_pretrained(model_dir(tag),local_files_only=True,
          trust_remote_code=False,dtype=dtype,attn_implementation='sdpa').to('mps').eval()
    assert len(model.model.layers)==28 and model.dtype==dtype
    C['model']['repo']=model_id(tag)
    def decide(messages,tools,free=False):
        assert not free
        row=tokenize(tok,dict(messages=messages,tools=tools))
        x=torch.tensor([row['input_ids']],device='mps')
        logits=model(x,use_cache=False,logits_to_keep=1).logits[0,-1].float().cpu()
        assert torch.isfinite(logits).all()
        scores={d:logits[k].item() for d,k in TOKENS.items()}
        best=int(logits.argmax())
        direction=min(TOKENS,key=lambda d:(-scores[d],TOKENS[d]))
        return dict(**row,logits=scores,top_id=best,top_logit=logits[best].item(),action=direction)
    t0=time.monotonic()
    with torch.inference_mode(),data.open('a') as out,Harness() as agent:
        for j,job in enumerate(requests[len(rows):],len(rows)+1):
            i,a,q=job
            row=dict(id=i,condition=a,model=C['model']['repo'],**agent.proposal(q,decide))
            check_one(tag,job,row)
            log_line(out,row)
            if j%8==0 or j==1:print(now(),tag,j,round(time.monotonic()-t0,1),flush=True)
    frozen()
    assert len(lines(data))==128
    write(meta,dict(started_utc=begin,ended_utc=now(),resumed_after=len(rows),model=model_id(tag),revision=None,
          runtime=dict(python=platform.python_version(),platform=platform.platform(),torch=torch.__version__,
                       numpy=numpy.__version__,transformers=transformers.__version__,jinja2=jinja2.__version__,
                       tokenizers=tokenizers.__version__,batch=1,device='MPS',dtype=dtype_name,
                       padding=False,use_cache=False,attention='sdpa'),
          local_sha256=hashes,sha256={p.name:sha(p) for p in [data,LOCK]}))
    print(now(),tag,'complete',flush=True)
if __name__=='__main__':
    assert __debug__
    if sys.argv[1]=='freeze':frozen(True)
    else:run(sys.argv[1])
