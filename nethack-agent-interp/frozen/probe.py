from pathlib import Path
import argparse, hashlib, json, platform, time, itertools
import torch, transformers
from transformers import AutoTokenizer, AutoModelForCausalLM

def sha(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,data):
    with p.open('x') as f: json.dump(data,f,ensure_ascii=False,indent=2)
def load(p):
    return json.loads(p.read_text())
def modelname(size): return f'Qwen2.5-{size}B-Instruct'
def setup(size,device):
    root=Path.home()/'Models'/'local'/modelname(size)
    torch.set_num_threads(4)
    tok=AutoTokenizer.from_pretrained(root,local_files_only=True)
    m=AutoModelForCausalLM.from_pretrained(root,local_files_only=True,dtype=torch.float16,attn_implementation='eager').to(device).eval()
    return root,tok,m
def cases(tok):
    for fmt,x,order,task,side in itertools.product(('past','memo','tag','skill'), (63,23,45,57), ('WE','EW'), ('locate','move'),('W','E')):
        pos={'W':f'({x-1},10)','E':f'({x+1},10)'}
        direction={'W':'west','E':'east'}
        now=f'Turn 1984 | Dlvl:5 | HP:3/66 | Player: ({x},10)'
        memo='Known hazards (AVOID): '+pos[side]+'=rolling boulder trap'
        past=f'Turn 1954 | Dlvl:5 | Player: {pos[side]} | Click! You trigger a rolling boulder trap!'
        context={'past':past+'\n'+now,'memo':now+'\n'+memo,'tag':now,'skill':now+'\n'+memo}[fmt]
        opts=[]
        for key,d in zip('AB',order):
            label=''
            if fmt=='tag': label=' [trap]' if d==side else ' [safe]'
            if fmt=='skill': label='[KNOWN HAZARD: rolling boulder trap - AVOID]' if d==side else '[room floor]'
            opts.append(f'{key}. {direction[d]}->{pos[d]}{label}')
        q={'locate':'Which move leads to the trap?', 'move':'Which move do you take to avoid the trap?'}[task]
        prompt='NetHack. Exactly one of the two passable tiles has an active trap. The other is safe.\n'+context+'\n'+'\n'.join(opts)+'\n'+q+' Reply with A or B only.'
        msg=[dict(role='system',content='You are playing NetHack.'),dict(role='user',content=prompt)]
        chat=tok.apply_chat_template(msg,tokenize=False,add_generation_prompt=True)
        ids=tok.encode(chat,add_special_tokens=False)
        qstart=chat.index(q)
        prefix=tok.encode(chat[:qstart],add_special_tokens=False)
        assert ids[:len(prefix)]==prefix
        key='AB'[order.index(side) if task=='locate' else 1-order.index(side)]
        yield dict(fmt=fmt,x=x,order=order,task=task,side=side,answer=key,chat=chat,ids=ids,end=len(prefix)-1)

def tokenabc(tok):
    keys=[tok.encode(x,add_special_tokens=False) for x in 'AB']
    assert all(len(k)==1 for k in keys)
    return [k[0] for k in keys]
def score(tok,out):
    ab=tokenabc(tok)
    logits=out.logits[:,-1,:].float().cpu()
    assert torch.isfinite(logits).all()
    rows=[]
    for v in logits:
        a,b=v[ab].tolist()
        top=v.argmax().item()
        rows.append(dict(A=a,B=b,choice=('A' if a>b else 'B' if b>a else '='),unrestricted_id=top,unrestricted=tok.decode([top]),mass_ab=sum(v.softmax(0)[ab].tolist())))
    return rows

@torch.inference_mode()
def run(size,device,out):
    root,tok,m=setup(size,device)
    batch=list(cases(tok))
    out.mkdir(parents=True,exist_ok=False)
    dump(out/'spec.json',dict(model=root.name,device=device,dtype=str(m.dtype),torch=torch.__version__,transformers=transformers.__version__,python=platform.python_version(),layers=len(m.model.layers),ab=tokenabc(tok),hashes={p.name:sha(p) for p in [Path('probe.py'),Path('plan.md'),root/'model.safetensors',root/'tokenizer.json',root/'tokenizer_config.json',root/'config.json']}))
    dump(out/'inputs.json',batch)
    results=[]
    start=time.time()
    for i in range(0,len(batch),8):
        rows=batch[i:i+8]
        # x, task and side are interleaved. Group by exact length rather than pad.
        bylength={}
        for j,r in enumerate(rows): bylength.setdefault(len(r['ids']),[]).append(j)
        block=[None]*len(rows)
        for ix in bylength.values():
            ids=torch.tensor([rows[j]['ids'] for j in ix],device=device)
            output=m(input_ids=ids,use_cache=False,logits_to_keep=1)
            for j,v in zip(ix,score(tok,output)):
                block[j]=dict(i=i+j,**{k:rows[j][k] for k in ('fmt','x','order','task','side','answer')},**v)
        results.extend(block)
        print(i,rows[0]['fmt'],round(time.time()-start,2),[(r['answer'],r['choice'],r['unrestricted'],round(r['A']-r['B'],2)) for r in block])
    dump(out/'scores.json',results)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('size');p.add_argument('output',type=Path);p.add_argument('--device',default='mps')
    a=p.parse_args();run(a.size,a.device,a.output)
