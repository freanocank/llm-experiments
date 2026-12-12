"""Offline word generation. Only early probes receive additional scoring of canonical strings."""
from materials import *
import time, platform
import torch,transformers
from transformers import AutoModelForCausalLM,AutoTokenizer
SEED=20261212
def batch(net,tok,rs,idx,extra):
    b=len(rs);n=len(rs[0]['ids'])
    ids=torch.tensor([r['ids'] for r in rs],device='mps')
    mask=torch.ones(n,n,dtype=torch.bool).tril()[None,None].repeat(b,1,1,1).to('mps')
    out=net(input_ids=ids,attention_mask=mask,use_cache=True,logits_to_keep=1)
    first=out.logits[:,-1,:].float().cpu()
    assert torch.isfinite(first).all()
    top=first.topk(2,dim=-1)
    stops=[None]*b;seq=[[] for _ in rs]
    for step in range(12):
        nxt=out.logits[:,-1,:].argmax(dim=-1)
        for i,tid in enumerate(nxt.tolist()):
            if stops[i]:continue
            seq[i].append(tid)
            if tid==tok.eos_token_id:stops[i]='eos'
            elif '\n' in tok.decode([tid]):stops[i]='newline'
        if all(stops) or step==11:break
        out=net(input_ids=nxt[:,None],past_key_values=out.past_key_values,use_cache=True,logits_to_keep=1)
    full=None
    if extra:
        # The decoded continuation has already been recorded. Retain only the prompt in the cache.
        cand=[x for r in rs for x in r['candidates']]
        logp=first.log_softmax(-1)
        full=[[logp[j//2,x[0]].item()] for j,x in enumerate(cand)]
        limit=max(map(len,cand))
        if limit>1:
            cache=out.past_key_values
            cache.crop(n)
            assert cache.get_seq_length()==n
            cache.batch_repeat_interleave(2)
            for step in range(1,limit):
                prev=torch.tensor([[x[step-1] if step<=len(x) else 0] for x in cand],device='mps')
                ans=net(input_ids=prev,past_key_values=cache,use_cache=True,logits_to_keep=1)
                cache=ans.past_key_values
                probs=ans.logits[:,-1,:].float().cpu().log_softmax(-1)
                assert torch.isfinite(probs).all()
                for j,x in enumerate(cand):
                    if step<len(x):full[j].append(probs[j,x[step]].item())
    for i,r in enumerate(rs):
        raw=tok.decode(seq[i][:-1] if stops[i]=='eos' else seq[i],clean_up_tokenization_spaces=False)
        v=[first[i,c[0]].item() for c in r['candidates']]
        yield dict(id=r['id'],arm=r['kind']+str(r['pack']),output=raw.split('\n')[0].strip(),
                   token_ids=seq[i],stop=stops[i] or 'limit',batch=idx,batch_size=b,logits=v,
                   margin=v[0]-v[1],top_ids=top.indices[i].tolist(),top_logits=top.values[i].tolist(),
                   candidate_logprobs=full[2*i:2*i+2] if extra else None)
@torch.inference_mode()
def run(m,stage,tag):
    assert m in MODELS and stage in ('early','test') and re.fullmatch(r'run[0-9]+',tag)
    lock=verify(obj(B/'design_lock.json'))
    if stage=='test':
        verify(obj(B/'prediction_lock.json'))
        assert digest(B/'design_lock.json')==obj(B/'prediction_lock.json')['design_sha256']
    dest=B/f'{m}_{stage}_{tag}'
    dest.mkdir(exist_ok=False)
    start=time.monotonic();torch.set_num_threads(4);torch.manual_seed(SEED)
    assert torch.backends.mps.is_available()
    tok=AutoTokenizer.from_pretrained(snapshot(m),local_files_only=True)
    inputs=collections.defaultdict(list)
    for r in read(B/(m+'_inputs.jsonl')):
        if r['kind'] in ('AB' if stage=='early' else 'GE'):inputs[len(r['ids'])].append(r)
    groups=[v[i:i+16] for v in inputs.values() for i in range(0,len(v),16)]
    meta=dict(start=now(),stage=stage,model=MODELS[m][:2],seed=SEED,eos=tok.eos_token_id,
              python=platform.python_version(),platform=platform.platform(),device='mps',dtype='bfloat16',
              attention='sdpa',torch=torch.__version__,transformers=transformers.__version__,
              design_sha256=digest(B/'design_lock.json'),prediction_sha256=digest(B/'prediction_lock.json') if stage=='test' else None,
              command=f'../../.venv/bin/python -B run.py {m} {stage} {tag}')
    put(dest/'settings.json',meta);print(dump(meta),flush=True)
    net=AutoModelForCausalLM.from_pretrained(snapshot(m),dtype=torch.bfloat16,attn_implementation='sdpa',local_files_only=True).to('mps').eval()
    count=0
    with (dest/'records.jsonl').open('x') as f:
        for i,rows in enumerate(groups):
            assert len(rows)%2==0 and all(x['id']==y['id'] and x['pack']==y['pack'] and x['kind']+y['kind'] in ('AB','GE') for x,y in zip(rows[::2],rows[1::2]))
            for z in batch(net,tok,rows,i,stage=='early'):
                print(dump(z),file=f);count+=1
            f.flush()
            if i%5==0 or i==len(groups)-1:print(now(),i+1,len(groups),count,round(time.monotonic()-start,2),flush=True)
    assert count==960
    verify(lock)
    if stage=='test':verify(obj(B/'prediction_lock.json'))
    put(dest/'finished.json',dict(end=now(),records=count,sha256=digest(dest/'records.jsonl'),seconds=time.monotonic()-start))
if __name__=='__main__':run(*sys.argv[1:])
