"""Within-model tool interface sensitivity. Free calls, plus reversed enum on a fixed prefix."""
import sys,datetime,time,json,re
from policy import C,O,I,Harness,Local,lines,write,SCHEMA,parse,DIR,PREFIX
from maps import question
import replica04 as rep
from transfer import sha
TAGS=['4B','1.5B','7B']
def lock(create=False):
    files={p.name:sha(p) for p in [I/'free04.py',I.parent/'transfer-lock.json',O/'layouts.jsonl',I/'policy.py',I/'replica04.py',I/'dsh.mjs']}
    p=I.parent/'free-lock.json'
    if create:
        with p.open('x') as f:json.dump(dict(files=files,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
             protocol='First eight families, both camera positions, variants zero and two. Exact schema after XML stripping on 4B, single matching JSON call on 2.5. Default order unconstrained; reverse enum constrained; compare against primary constrained. Exploratory.'),f,indent=2)
    assert json.loads(p.read_bytes())['files']==files
def parse25(text):
    m=re.fullmatch(r'\s*<tool_call>\s*(\{.*\})\s*</tool_call>\s*',text,flags=re.S)
    if not m:return None
    try:x=json.loads(m[1])
    except ValueError:return None
    return next((d for d in DIR if x==dict(name='propose_action',arguments=dict(direction=d))),None)
def subset():
    rows=[r for r in lines(O/'layouts.jsonl') if int(r['family'][1:])<8 and r['variant'] in [0,2]]
    assert len(rows)==32
    return rows
class Native:
    def __init__(self,tag):
        import torch
        from transformers import AutoTokenizer,AutoModelForCausalLM
        self.torch=torch
        rep.local_files(tag)
        base=rep.model_dir(tag)
        self.tok=AutoTokenizer.from_pretrained(base,local_files_only=True)
        self.net=AutoModelForCausalLM.from_pretrained(base,local_files_only=True,trust_remote_code=False,
            dtype=getattr(torch,rep.SPECS[tag][1]),attn_implementation='sdpa').to('mps').eval()
        C['model']['repo']='Qwen/Qwen2.5-'+tag+'-Instruct'
    def __call__(self,messages,tools,free):
        from transformers import GenerationConfig
        t=self.torch
        prompt=self.tok.apply_chat_template(messages,tools=tools,tokenize=False,add_generation_prompt=True)
        x=self.tok.encode(prompt,add_special_tokens=False)
        row=dict(messages=messages,tools=tools,rendered=prompt,input_ids=x)
        with t.inference_mode():
            if free:
                q=t.tensor([x],device='mps')
                cfg=GenerationConfig(max_new_tokens=64,do_sample=False,repetition_penalty=1.0,eos_token_id=[151645,151643],pad_token_id=151643)
                ids=self.net.generate(q,attention_mask=t.ones_like(q),generation_config=cfg)[0,len(x):].tolist()
                eos=ids[-1] in (151645,151643)
                raw=self.tok.decode(ids[:-1] if eos else ids,skip_special_tokens=False)
                row.update(raw=raw,output_ids=ids,action=parse25(raw),stop='eos' if eos else 'limit')
            else:
                assert self.tok.encode(prompt+rep.NATIVE,add_special_tokens=False)==x+rep.PREFIX
                z=self.net(t.tensor([x+rep.PREFIX],device='mps'),use_cache=False,logits_to_keep=1).logits[0,-1].float().cpu()
                assert t.isfinite(z).all()
                logits={d:z[i].item() for d,i in rep.TOKENS.items()}
                row.update(logits=logits,action=min(logits,key=lambda d:(-logits[d],rep.TOKENS[d])),top_id=int(z.argmax()))
        return row
def file(tag):return O/('free_'+tag.replace('.','p').lower()+'.jsonl')
def run(tag):
    start=time.monotonic()
    model=Local() if tag=='4B' else Native(tag)
    order=SCHEMA['parameters']['properties']['direction']['enum']
    with Harness() as agent,file(tag).open('x') as f:
        for j,r in enumerate(subset(),1):
            for mode in ['free','reverse']:
                if mode=='reverse':order.reverse()
                try:
                    reply=agent.proposal(question(r['grid']),model,mode=='free')
                    write(f,dict(id=r['id'],mode=mode,**reply))
                finally:
                    if mode=='reverse':order.reverse()
            if j%4==0:print(tag,j,round(time.monotonic()-start,1),flush=True)
def summarize(tag):
    base={r['id']:r for r in lines(O/'transfer.jsonl' if tag=='4B' else rep.paths(tag)[0])}
    rows=lines(file(tag))
    assert len(rows)==64
    res={}
    for mode in ('free','reverse'):
        data=[r for r in rows if r['mode']==mode]
        tokens=DIR if tag=='4B' else rep.TOKENS
        assert len(data)==32
        for r,task in zip(data,subset(),strict=True):
            q=base[r['id']]
            assert task['id']==r['id'] and r['messages']==q['messages']
            assert r['agent']['actions']==([r['action']] if r['action'] else [])
            if mode=='free':
                assert r['tools']==q['tools'] and r['rendered']==q['rendered']
                assert r['action']==(parse(r['raw']) if tag=='4B' else parse25(r['raw']))
            else:
                assert r['tools'][0]['function']['parameters']['properties']['direction']['enum']==list(reversed(DIR))
                assert r['action']==min(tokens,key=lambda d:(-r['logits'][d],tokens[d]))
        res[mode]=dict(n=len(data),valid=sum(r['action'] is not None for r in data),
            same=sum(r['action']==base[r['id']]['action'] for r in data),
            hit=sum(r['action']==base[r['id']]['optimal'] for r in data),
            baseline=sum(base[r['id']]['action']==base[r['id']]['optimal'] for r in data),
            actions={d:sum(r['action']==d for r in data) for d in DIR})
    return res
if __name__=='__main__':
    cmd=sys.argv[1]
    lock(cmd=='freeze')
    if cmd in TAGS:run(cmd)
    if cmd in ['create','verify']:
        x={tag:summarize(tag) for tag in TAGS}
        p=O/'interface.json'
        if cmd=='create':rep.write(p,x)
        assert json.loads(p.read_bytes())==x
        print('PASS interface',x)
