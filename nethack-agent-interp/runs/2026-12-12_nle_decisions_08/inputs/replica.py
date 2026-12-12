"""Study 08. Local-only Qwen2.5 dsh tool proposals with pinned templates and checkpoints."""
from policy import I,O,Harness,C,SCHEMA,write as log_line
import itertools,random,math
SYSTEM="你是一个游戏助手。请按用户要求选择下一步。"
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

ORDERS=('xy','yx')
ARMS=('base','edit','same')
LOCK=OUT/'replica_lock.json'
STYLE='route'
def model_id(tag):
    return f'Qwen/Qwen2.5-{tag}-Instruct'
def paths(tag):
    return OUT/f'replica_{SPECS[tag][0]}.jsonl',OUT/f'replica_{SPECS[tag][0]}_meta.json'
def qargs(q):
    return dict(messages=[dict(role='system',content=SYSTEM),dict(role='user',content=q)],
                tools=[dict(type='function',function=SCHEMA)])
def subset():
    from study import fixtures
    ts=fixtures()[:12]
    assert [t['id'] for t in ts]==[f's{i:02d}' for i in range(12)]
    assert {(t['axis'],t['distance']) for t in ts}==set(itertools.product(TOKENS,(2,3,4)))
    assert len({t['seed'] for t in ts})==12
    for t in ts:
        for a in TOKENS:
            assert len(t['reference'][a]['path'])==t['distance']+2*int(a!=t['axis'])
    return ts
def jobs():
    from study import prompt
    rng=random.Random(12120816)
    for t in subset():
        pairs=list(itertools.product(ORDERS,ARMS))
        rng.shuffle(pairs)
        for order,arm in pairs:
            yield t['id'],order,arm,prompt(t,STYLE,order,arm)
def frozen(new=False):
    refs=[I/n for n in ('replica_plan.md','replica.py','replica_check.py','replica.sh','study.py','dsh.mjs',
                        'policy.py','config.json','wild_design.py')]+[O/'wild_seeds.json',O/'wild_lock.json']
    spec=dict(files={p.name:sha(p) for p in refs},models={model_id(t):PINS[t] for t in SPECS},
              prompts=[dict(id=i,style=STYLE,order=o,arm=a,sha256=hashlib.sha256(q.encode()).hexdigest()) for i,o,a,q in jobs()])
    assert len(spec['prompts'])==72
    if new:
        assert not any(p.exists() for t in SPECS for p in paths(t))
        write(LOCK,dict(utc=now(),inputs=spec))
    assert json.loads(LOCK.read_bytes())['inputs']==spec
def check_one(tag,job,row,tok=None):
    i,o,a,q=job
    assert (row['id'],row['style'],row['order'],row['arm'],row['model'])==(i,STYLE,o,a,model_id(tag))
    assert qargs(q)=={k:row[k] for k in KEYS}
    assert row['prefix_ids']==PREFIX and row['candidate_ids']==TOKENS and row['prefix']==NATIVE
    assert row['prompt_length']>0 and row['input_ids'][row['prompt_length']:]==PREFIX and q in row['rendered']
    assert set(row['logits'])==set(TOKENS) and all(map(math.isfinite,row['logits'].values()))
    assert math.isfinite(row['top_logit']) and row['top_logit']>=max(row['logits'].values())
    for d,k in TOKENS.items():
        if k==row['top_id']:assert row['top_logit']==row['logits'][d]
    d=min(TOKENS,key=lambda d:(-row['logits'][d],TOKENS[d]))
    assert row['action']==d
    assert row['agent']=={'type':'result','requested':1,'actions':[d]}
    if tok is not None:
        for k,v in tokenize(tok,qargs(q)).items():assert v==row[k],(i,o,a,k)
def tok_for(tag):
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(model_dir(tag),local_files_only=True,trust_remote_code=False)
def preflight():
    frozen()
    from collections import Counter
    from transformers import __version__
    import torch
    assert torch.backends.mps.is_available()
    print(now(),'torch',torch.__version__,'MPS available, transformers',__version__,flush=True)
    seen={}
    for tag in SPECS:
        tok=tok_for(tag)
        for fname,h in PINS[tag].items():
            if not fname.endswith('.safetensors'):assert sha(model_dir(tag)/fname)==h
        count=Counter()
        for i,o,a,q in jobs():
            z=tokenize(tok,qargs(q))
            assert seen.setdefault((i,o,a),z['input_ids'])==z['input_ids']
            count[(a,z['prompt_length'])]+=1
        assert len(seen)==72
        print(tag,sorted(count.items()),flush=True)
    print('PASS local tokenizers and paired requests, no model loaded')
def run(tag):
    frozen()
    import torch,transformers,jinja2,numpy,tokenizers
    assert torch.backends.mps.is_available()
    torch.set_num_threads(3)
    data,meta=paths(tag)
    if meta.exists():
        info=json.loads(meta.read_bytes())
        assert info['sha256']=={p.name:sha(p) for p in [data,LOCK]}
        assert info['local_sha256']==PINS[tag] and info['model']==model_id(tag)
        assert len(lines(data))==72
        print(tag,'already completed, no model loaded')
        return
    begin=now()
    print(begin,tag,'verifying weights',flush=True)
    hashes=local_files(tag)
    tok=tok_for(tag)
    requests=list(jobs())
    if data.exists() and data.stat().st_size:
        assert data.read_bytes().endswith(b'\n'), 'Preserve incomplete final record for manual recovery'
    rows=lines(data) if data.exists() else []
    assert len(rows)<=len(requests)==72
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
            i,o,a,q=job
            row=dict(id=i,style=STYLE,order=o,arm=a,model=C['model']['repo'],**agent.proposal(q,decide))
            check_one(tag,job,row)
            log_line(out,row)
            if j%8==0 or j==1:print(now(),tag,j,round(time.monotonic()-t0,1),flush=True)
    frozen()
    assert len(lines(data))==72
    write(meta,dict(started_utc=begin,ended_utc=now(),resumed_after=len(rows),model=model_id(tag),revision=None,
          runtime=dict(python=platform.python_version(),platform=platform.platform(),torch=torch.__version__,
                       numpy=numpy.__version__,transformers=transformers.__version__,jinja2=jinja2.__version__,
                       tokenizers=tokenizers.__version__,batch=1,device='MPS',dtype=dtype_name,
                       padding=False,use_cache=False,attention='sdpa'),
          local_sha256=hashes,sha256={p.name:sha(p) for p in [data,LOCK]}))
    print(now(),tag,'complete',flush=True)
if __name__=='__main__':
    assert __debug__ and len(sys.argv)==2
    cmd=sys.argv[1]
    if cmd=='freeze':
        frozen(not LOCK.exists())
        print('PASS replica lock',sha(LOCK))
    elif cmd=='preflight':preflight()
    else:
        assert cmd in SPECS
        run(cmd)
