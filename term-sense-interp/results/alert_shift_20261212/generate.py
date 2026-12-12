"""Greedy offline inference on matched fresh packs, with isolated immutable runs."""
from prepare import *
import platform, time, traceback
import torch, transformers
from infer import batch, SEED
from transformers import AutoModelForCausalLM, AutoTokenizer
@torch.inference_mode()
def run(m, tag):
    lock=verify()
    assert m in MODELS and tag.startswith(m+'_run') and tag[len(m)+4:].isdigit()
    folder=BASE/tag
    folder.mkdir(exist_ok=False)
    t=time.monotonic()
    torch.set_num_threads(4)
    torch.manual_seed(SEED)
    assert torch.backends.mps.is_available()
    tok=AutoTokenizer.from_pretrained(snapshot(m),local_files_only=True)
    jobs=collections.defaultdict(list)
    for r in read(BASE/(m+'_inputs.jsonl')):jobs[len(r['ids'])].append(r)
    tasks=[v[i:i+8] for v in jobs.values() for i in range(0,len(v),8)]
    metadata=dict(start=now(),model=MODELS[m][:2],eos=tok.eos_token_id,seed=SEED,
        torch=torch.__version__,transformers=transformers.__version__,python=platform.python_version(),
        platform=platform.platform(),device='mps',dtype='bfloat16',attention='sdpa',lock_sha256=digest(BASE/'lock.json'),
        command='../../.venv/bin/python -B generate.py '+m+' '+tag)
    put(folder/'settings.json',metadata)
    print(dump(metadata),flush=True)
    net=AutoModelForCausalLM.from_pretrained(snapshot(m),dtype=torch.bfloat16,attn_implementation='sdpa',local_files_only=True).to('mps').eval()
    count=0
    with (folder/'records.jsonl').open('x') as out:
        for n,group in enumerate(tasks):
            assert len(group)%2==0 and all(x['id']==y['id'] and x['pack']==y['pack'] and x['kind']+y['kind']=='GE' for x,y in zip(group[::2],group[1::2]))
            for row in batch(net,tok,group,m,n,False):
                print(dump(row),file=out)
                count+=1
            out.flush()
            if n%5==0 or n+1==len(tasks): print(now(),n+1,len(tasks),count,round(time.monotonic()-t,2),flush=True)
    assert count==480
    verify()
    put(folder/'finished.json',dict(end=now(),records=count,seconds=time.monotonic()-t,sha256=digest(folder/'records.jsonl')))
if __name__=='__main__': run(*sys.argv[1:])
