"""Two-stage generation with shared immutable prefix copies and matched unpadded batches."""
from design import *
import torch,transformers,sys,time,copy,platform
from transformers import AutoTokenizer,AutoModelForCausalLM
STAGES={'early':['A1','B1','A2','B2'],'test':['G1','E1','G2','E2','G3','E3']}
def first_stats(t):
    z=t.float().cpu()
    assert torch.isfinite(z).all()
    v,ids=z.topk(6,dim=1)
    lp=z.log_softmax(1)
    entropy=-(lp*lp.exp()).sum(1)
    return [dict(top=ids[i].tolist(),logits=v[i].tolist(),h=entropy[i].item(),p1=lp[i,ids[i,0]].exp().item()) for i in range(len(v))]
def decode(net,tok,out):
    n=len(out.logits)
    stats=first_stats(out.logits[:,-1])
    seq=[[] for _ in stats];stop=[None]*n
    for step in range(12):
        nxt=out.logits[:,-1].argmax(dim=1)
        for i,t in enumerate(nxt.tolist()):
            if stop[i]:continue
            seq[i].append(t)
            if t==tok.eos_token_id:stop[i]='eos'
            elif '\n' in tok.decode([t]):stop[i]='newline'
        if all(stop) or step==11:break
        out=net(input_ids=nxt[:,None],past_key_values=out.past_key_values,use_cache=True,logits_to_keep=1)
    for j,a in enumerate(stats):
        s=tok.decode(seq[j][:-1] if stop[j]=='eos' else seq[j],clean_up_tokenization_spaces=False)
        a.update(output=s.split('\n')[0].strip(),tokens=seq[j],stop=stop[j] or 'limit')
    return stats
@torch.inference_mode()
def run(m,stage,tag):
    assert m in MODELS and stage in STAGES and re.fullmatch('run[0-9]+',tag)
    locks=['design_lock.json']+(['prediction_lock.json'] if stage=='test' else [])
    verify(*locks)
    folder=B/f'{m}_{stage}_{tag}';folder.mkdir(exist_ok=False)
    start=time.monotonic();torch.manual_seed(121296);torch.set_num_threads(4)
    assert torch.backends.mps.is_available()
    tok=AutoTokenizer.from_pretrained(snapshot(m),local_files_only=True)
    meta=dict(model=MODELS[m],stage=stage,start=now(),seed=121296,device='mps',dtype='bfloat16',attention='sdpa',
              torch=torch.__version__,transformers=transformers.__version__,platform=platform.platform(),python=platform.python_version(),
              command=f'../../.venv/bin/python -B run.py {m} {stage} {tag}',eos=tok.eos_token_id,
              locks={name:sig(B/name) for name in locks})
    put(folder/'settings.json',meta);print(meta,flush=True)
    net=AutoModelForCausalLM.from_pretrained(snapshot(m),local_files_only=True,dtype=torch.bfloat16,attn_implementation='sdpa').to('mps').eval()
    inputs=obj(B/(m+'_inputs.json'));num=0;idx=0
    with (folder/'records.jsonl').open('x') as f,(folder/'probes.jsonl').open('x') as probes:
        for k in STAGES[stage]:
            pack=inputs[k];base=pack['prefix']
            prefix=net(input_ids=torch.tensor([base],device='mps'),use_cache=True,logits_to_keep=1).past_key_values
            by=collections.defaultdict(list)
            for i,r in pack['items'].items():by[len(r['suffix'])].append(i)
            for group in by.values():
                for j in range(0,len(group),48):
                    ids=group[j:j+48];tails=[pack['items'][i]['suffix'] for i in ids]
                    assert prefix.get_seq_length()==len(base)
                    kv=copy.deepcopy(prefix);kv.batch_repeat_interleave(len(ids))
                    out=net(input_ids=torch.tensor(tails,device='mps'),past_key_values=kv,use_cache=True,logits_to_keep=1)
                    stats=decode(net,tok,out)
                    for i,a in zip(ids,stats):
                        emit(f,dict(id=i,arm=k,batch=idx,n=len(ids),**a))
                    num+=len(ids);idx+=1;f.flush()
                    del kv,out
            del prefix
            # Eight fixed sources per pack, full forward passes independent of prefix reuse.
            for i in list(pack['items'])[::48]:
                raw=net(input_ids=torch.tensor([base+pack['items'][i]['suffix']],device='mps'),use_cache=False,logits_to_keep=1)
                emit(probes,dict(id=i,arm=k,**first_stats(raw.logits[:,-1])[0]))
            probes.flush()
            print(now(),k,num,round(time.monotonic()-start,1),flush=True)
    assert num==384*len(STAGES[stage])
    verify(*locks)
    put(folder/'finished.json',dict(end=now(),records=num,seconds=time.monotonic()-start,sha256=sig(folder/'records.jsonl'),probes=sig(folder/'probes.jsonl')))
if __name__=='__main__':run(*sys.argv[1:])
