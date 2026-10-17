"""Recompute exact continuation scores without inserted spaces, no quantization.
Serial candidates and selected logits reduce peak memory; first record verifies
selected-logit forward against full-logit forward. Dependency hashes join identity.
"""
from pathlib import Path
import sys, json, argparse, hashlib, gc, time
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts'))
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from _readout import continuation_ids, resolve_model_path, atomic_write_jsonl, load_done_keys
from _run_guard import prepare_run, finish_run

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--model',required=True); ap.add_argument('--tag',required=True)
    ap.add_argument('--dataset',required=True); ap.add_argument('--dtype',default='bfloat16')
    ap.add_argument('--limit',type=int,default=0)
    args=ap.parse_args()
    records=[json.loads(x) for x in Path(args.dataset).read_text().splitlines() if x.strip()][:args.limit or None]
    out=ROOT/'results/completion'/f'{args.tag}.jsonl'
    mp=resolve_model_path(args.model)
    settings={'dtype':args.dtype,'device':'mps','definition':'prefix-stable-no-inserted-space-v2',
              'use_cache':False,'selected_logits':True,
              'dependencies':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'scripts').glob('*.py'))}}
    manifest=prepare_run(out,records,mp,settings,__file__)
    rows,done=load_done_keys(out)
    tok=AutoTokenizer.from_pretrained(mp,local_files_only=True)
    model=AutoModelForCausalLM.from_pretrained(mp,dtype=getattr(torch,args.dtype),local_files_only=True,low_cpu_mem_usage=True).to('mps').eval()
    start=time.time(); verified=False
    for r in records:
        if (r['term'],r['condition']) in done: continue
        ids=tok(r['prompt'],add_special_tokens=False)['input_ids']
        row={k:r[k] for k in ('term','condition','cand_everyday','cand_gaming')}
        for role in ('everyday','gaming'):
            cids=continuation_ids(tok,r['prompt'],r['cand_'+role])
            if not cids: raise ValueError('Empty continuation')
            # Input excludes the final candidate token: its last logit predicts it.
            seq=ids+cids[:-1]; t=torch.tensor([seq],device='mps')
            with torch.no_grad():
                selected=model(t,use_cache=False,logits_to_keep=len(cids)).logits[0].float().cpu()
                if not verified:
                    full=model(t,use_cache=False).logits[0,-len(cids):].float().cpu()
                    err=(full-selected).abs().max().item()
                    if not torch.allclose(full,selected,atol=0.001 if args.dtype=='float32' else 0.3,rtol=0.01):
                        raise RuntimeError(f'selected logits mismatch {err}')
                    print('selected_logits_full_forward_max_error',err,flush=True)
                    (ROOT/'results/completion/evidence'/f'{args.tag}-selected-logits.json').write_text(json.dumps({'max_error':err,'dtype':args.dtype}))
                    verified=True; del full
            lp=torch.log_softmax(selected,dim=-1)
            values=[lp[i,tid].item() for i,tid in enumerate(cids)]
            row[role+'_logprobs']=values; row[role+'_token_ids']=cids
            row['n_tok_'+role]=len(cids)
            row['word_logp_'+role]=sum(values); row['word_logp_norm_'+role]=sum(values)/len(values)
            del t,selected,lp
            gc.collect(); torch.mps.empty_cache()
        row['margin_first_soft']=row['gaming_logprobs'][0]-row['everyday_logprobs'][0]
        row['margin_seq_norm']=row['word_logp_norm_gaming']-row['word_logp_norm_everyday']
        row['margin_word']=row['margin_seq_norm']
        row['margin_word_raw']=row['word_logp_gaming']-row['word_logp_everyday']
        row['prefix_ok_both']=True
        rows.append(row); done.add((r['term'],r['condition']))
        if len(rows)%10==0:
            atomic_write_jsonl(out,rows); print(f'{len(rows)}/{len(records)} {time.time()-start:.0f}s',flush=True)
    atomic_write_jsonl(out,rows); finish_run(manifest,rows)
    print('COMPLETE',len(rows),flush=True)
if __name__=='__main__': main()
