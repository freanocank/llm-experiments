"""Inference with matched A/B lengths. Run each model in a new process."""
from design import W, MODELS, snapshot, read, dump, digest
import json, sys, time, platform, datetime, collections
import transformers,torch
from transformers import AutoModelForCausalLM,AutoTokenizer
SEED=20261212
def batches(rows):
    groups=collections.defaultdict(list)
    for r in rows:
        groups[(r['task'],r['kind']=='L',len(r['ids']))].append(r)
    for group in groups.values():
        for i in range(0,len(group),8):
            batch=group[i:i+8]
            if batch[0]['kind']!='L':
                assert len(batch)%2==0 and all(a['kind']=='A' and b['kind']=='B' and a['id']==b['id'] and a['pack']==b['pack'] for a,b in zip(batch[::2],batch[1::2]))
            yield batch
def batch(m,tok,rows,model,idx,probe=False):
    n=len(rows[0]['ids'])
    names=['reference','mask','cue','control','noise','self'] if probe else ['clean']
    data=rows*len(names)
    b=len(data)
    tokens=torch.tensor([r['ids'] for r in data],device='mps')
    mask=torch.ones((n,n),dtype=torch.bool).tril()[None,None].repeat(b,1,1,1)
    trace=[]
    if probe:
        assert len(rows)==2
        for i,r in enumerate(rows):
            x,y=r['sentence']
            a,d=r['demos']
            mask[2+i,0,x:y,a:d]=False
            assert (mask[2+i,0]!=mask[0,0]).sum()==(y-x)*(d-a)
        def patch(_module,_args,out):
            h=out[0] if isinstance(out,tuple) else out
            assert tuple(h.shape[:2])==(12,n) and not trace
            result=h.clone()
            for i,r in enumerate(rows):
                c,p=r['cue'],r['control']
                assert len(c)==len(p)>0
                seed=SEED+idx*2+i
                x=h[i,c,:].float().cpu()
                y=h[1-i,c,:].float().cpu()
                dist=(y-x).norm(dim=-1,keepdim=True)
                z=torch.randn(x.shape,generator=torch.Generator().manual_seed(seed))
                noise=(x+z/z.norm(dim=-1,keepdim=True)*dist).to(h.dtype)
                result[4+i,c,:]=h[1-i,c,:]
                result[6+i,p,:]=h[1-i,p,:]
                result[8+i,c,:]=noise.to(h.device)
                result[10+i,c,:]=h[i,c,:]
                trace.append(dict(seed=seed,dist=dist.flatten().tolist(),noise_dist=(noise.float()-x).norm(dim=-1).tolist(),
                    ctrl_dist=(h[1-i,p,:].float().cpu()-h[i,p,:].float().cpu()).norm(dim=-1).tolist()))
            return (result,)+out[1:] if isinstance(out,tuple) else result
        hook=m.model.layers[MODELS[model][2]-1].register_forward_hook(patch)
    try:
        out=m(input_ids=tokens,attention_mask=mask.to('mps'),use_cache=True,logits_to_keep=1)
    finally:
        if probe:hook.remove()
    assert not probe or len(trace)==2
    first=out.logits[:,-1,:].float().cpu()
    assert torch.isfinite(first).all()
    seq=[[] for _ in data]
    stop=[None]*b
    limit=48 if rows[0]['task']=='sentence' else 12
    for step in range(limit):
        nxt=out.logits[:,-1,:].argmax(dim=-1)
        for j,tid in enumerate(nxt.tolist()):
            if stop[j]: continue
            seq[j].append(tid)
            if tid==tok.eos_token_id:stop[j]='eos'
            elif '\n' in tok.decode([tid]):stop[j]='newline'
        if all(stop) or step+1==limit:break
        out=m(input_ids=nxt[:,None],past_key_values=out.past_key_values,use_cache=True,logits_to_keep=1)
    for j,r in enumerate(data):
        pred=tok.decode(seq[j][:-1] if stop[j]=='eos' else seq[j],clean_up_tokenization_spaces=False)
        cand=r['candidates']
        score=[first[j,v[0]].item() for v in cand] if r['distinct'] and r['task']=='word' else None
        yield dict(id=r['id'],task=r['task'],pack=r['pack'],arm=r['kind'],condition=names[j//len(rows)],
            batch=idx,batch_size=b,token_ids=seq[j],output=pred.split('\n')[0].strip(),stop=stop[j] or 'limit',
            logits=score,margin=score[0]-score[1] if score else None,trace=trace[j] if probe and j<2 else None)
def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
@torch.inference_mode()
def main(model,runid):
    lock=json.loads((W/'freeze.json').read_text())
    assert all(digest(W/p)==v for p,v in lock['files'].items())
    dest=W/runid
    dest.mkdir(exist_ok=False)
    t=time.monotonic()
    torch.set_num_threads(4)
    torch.manual_seed(SEED)
    tok=AutoTokenizer.from_pretrained(snapshot(model),local_files_only=True)
    rows=list(read(W/(model+'_inputs.jsonl')))
    m=AutoModelForCausalLM.from_pretrained(snapshot(model),dtype=torch.bfloat16,attn_implementation='sdpa',local_files_only=True).to('mps').eval()
    meta=dict(start=now(),model=MODELS[model],blocks=len(m.model.layers),torch=torch.__version__,transformers=transformers.__version__,python=platform.python_version(),platform=platform.platform(),eos=tok.eos_token_id,freeze=digest(W/'freeze.json'))
    print(dump(meta),flush=True)
    (dest/'settings.json').write_text(dump(meta)+'\n')
    probes=[r for r in rows if r['probe']]
    assert len(probes)==80
    jobs=list(batches(rows))
    work=jobs+[probes[i:i+2] for i in range(0,80,2)]
    count=0
    with (dest/'records.jsonl').open('x') as f:
        for i,group in enumerate(work):
            records=list(batch(m,tok,group,model,i,i>=len(jobs)))
            for z in records:print(dump(z),file=f)
            f.flush()
            count+=len(records)
            if i%5==0 or i+1==len(work):
                print(now(),i+1,'/',len(work),'batches',count,'records',round(time.monotonic()-t,1),'seconds',flush=True)
    assert count==1120
    (dest/'finished.json').write_text(dump(dict(end=now(),records=count,seconds=time.monotonic()-t,sha256=digest(dest/'records.jsonl')))+'\n')
if __name__=='__main__':
    main(sys.argv[1],sys.argv[2])
