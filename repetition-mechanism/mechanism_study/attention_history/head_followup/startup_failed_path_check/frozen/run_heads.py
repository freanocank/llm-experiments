"""Synthetic head ranking is independent of natural-loop intervention outcomes."""
from __future__ import annotations
import json
import os
from pathlib import Path
import random
import shutil
import sys
import time

STUDY=Path(__file__).resolve().parents[1];HISTORY=STUDY.parent;ROOT=HISTORY.parent
sys.path.insert(0,str(ROOT/'code'))
from common import append_row,digest,load_jsonl,now,save_json
from engine import Engine,cleanup,metrics
from head_router import HeadRouter,matched_random,select
sys.path.insert(0,str(HISTORY/'code'))
from run import anchor,generate
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer

SEEDS=[619,1237,2027];PROBE_SEEDS=[731,947,1213,1723,2003];KS=[8,24]


def main():
    out=STUDY/'runs';frozen=STUDY/'frozen'
    out.mkdir(parents=True,exist_ok=True);frozen.mkdir(exist_ok=True)
    if (out/'run_manifest.json').exists():raise RuntimeError('Existing run')
    assert json.loads((HISTORY/'runs/status.json').read_text())['status']=='complete'
    inherited=json.loads((HISTORY/'runs/run_manifest.json').read_text())
    for n,h in inherited['required_parent_sources_sha256'].items():assert digest(ROOT/n)==h
    cases=load_jsonl(HISTORY/'frozen/inputs.jsonl')
    for n in ['run_heads.py','head_router.py']:shutil.copy2(STUDY/'code'/n,frozen/n)
    shutil.copy2(STUDY/'PLAN.md',frozen/'PLAN.md')
    manifest={'created_utc':now(),'k':KS,'seeds':SEEDS,'probe_seeds':PROBE_SEEDS,
        'parent_manifest_sha256':digest(HISTORY/'runs/run_manifest.json'),
        'inputs_sha256':digest(HISTORY/'frozen/inputs.jsonl'),
        'frozen_sha256':{p.name:digest(p) for p in frozen.iterdir()},
        'shared_sha256':{str(p.relative_to(ROOT)):digest(p) for p in
            [ROOT/'code/engine.py',ROOT/'code/common.py',HISTORY/'code/run.py',HISTORY/'code/routing.py']},
        'probe':'five 50-token no-replacement samples, repeated four times; mean attention at q=50..199 to q+1-50',
        'normal_token_pool':'unique non-special token IDs in original frozen prompts; no generation outcomes used',
        'window':48,'copies':4,'model':inherited['model_path']}
    save_json(out/'run_manifest.json',manifest)
    started=time.time();model=engine=router=None
    def progress(stage,key):
        save_json(out/'status.json',{'status':'running','stage':stage,'current':key,
            'updated_utc':now(),'elapsed_seconds':round(time.time()-started,2),'pid':os.getpid()})
        print(stage,key,flush=True)
    try:
        torch.set_num_threads(4);torch.manual_seed(0)
        path=Path(inherited['model_path']);identity=inherited['identity']
        for n,h in identity['model_config_tokenizer_sha256'].items():assert digest(path/n)==h
        for name,expected in identity['weight_file_stats'].items():
            p=path/name
            assert [str(p.resolve()),p.stat().st_size,p.stat().st_mtime_ns]==expected,name
        progress('loading',str(path))
        tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
        model=AutoModelForCausalLM.from_pretrained(path,dtype=torch.bfloat16,
            local_files_only=True,low_cpu_mem_usage=True).to('mps').eval()
        assert model.config._attn_implementation=='sdpa'
        engine=Engine(model,tok);router=HeadRouter();router.install()
        all_rows=load_jsonl(ROOT/'frozen/behavior_observations.jsonl')
        pool=sorted({t for r in all_rows for t in r['prompt_token_ids']}-set(tok.all_special_ids))
        assert len(pool)>=50
        scores=[];probes=[]
        for seed in PROBE_SEEDS:
            progress('synthetic_probe',str(seed))
            unit=random.Random(seed).sample(pool,50);ids=unit*4
            with torch.inference_mode():
                router.probe=True
                state=model.model(input_ids=torch.tensor([ids],device='mps'),use_cache=False,return_dict=True)
                router.probe=False
            score=torch.stack([router.probe_scores[i] for i in range(1,29)])
            assert score.shape==(28,28) and torch.isfinite(score).all()
            scores.append(score);probes.append({'seed':seed,'unit_token_ids':unit,'input_token_ids':ids})
            del state;router.probe_scores={}
        stacked=torch.stack(scores)
        torch.save(stacked,out/'probe_scores.pt')
        save_json(out/'probe_inputs.json',{'pool_token_ids':pool,'probes':probes})
        selections={}
        for k in KS:
            candidates,heads=select(stacked.mean(0),k)
            random_sets={s:matched_random(heads,s) for s in SEEDS}
            selections[k]=(heads,random_sets)
            save_json(out/f'selection_k{k}.json',{'k':k,'candidates':candidates,'heads':heads,'random_sets':random_sets})
        for item in cases:
            row,cycle=item['record'],item['cycle'];rid=row['record_id'];unit=cycle['unit_token_ids']
            onset=cycle['start']+4*len(unit);start=len(row['prompt_token_ids'])+cycle['start']
            suffix=row['generated_token_ids'][:onset]
            progress('cache',rid)
            state,_,_=engine.state(row['prompt_token_ids'],suffix[:-1])
            cache=state.past_key_values;cache_len=cache.get_seq_length();del state
            designs=[]
            for k in KS:
                target,controls=selections[k]
                designs += [(k,'sham',None,target,'sham'),(k,'target_loop',None,target,'loop')]
                designs += [(k,'random_heads',s,controls[s],'loop') for s in SEEDS]
            target,_=selections[24]
            designs += [(24,'target_phase',None,target,'phase')]
            designs += [(24,'other_phase',s,target,'other_phase') for s in SEEDS]
            for k,arm,seed,heads,mode in designs:
                key=f'{rid}__k{k}__{arm}'+(f'_{seed}' if seed else '')
                progress('intervention',key)
                with torch.inference_mode(),router.use(heads,mode,start,len(unit),seed) as setting:
                    state=anchor(engine,cache,suffix[-1])
                    logits=model.lm_head(state.last_hidden_state[:,-1,:])[0].float().cpu()
                    output=generate(engine,state,unit)
                assert cache.get_seq_length()==cache_len
                if arm=='sham':assert output['generated_token_ids']==row['generated_token_ids'][onset:onset+48],key
                assert all(v==len(output['generated_token_ids']) for v in setting['calls'].values())
                append_row(out/'trials.jsonl',dict(trial_id=key,record_id=rid,k=k,arm=arm,mode=mode,seed=seed,
                    heads=heads,onset=onset,loop_start=start,period=len(unit),next=metrics(logits,tok),
                    mask_counts_checked=True,calls=setting['calls'],masks=list(setting['masks'].values()),**output))
                del state,logits;cleanup()
            del cache;cleanup()
        print('COMPLETE',flush=True)
        hashes={p.name:digest(p) for p in out.iterdir() if p.suffix in {'.jsonl','.pt','.json'}
                and p.name not in {'status.json','run_manifest.json'}}
        save_json(out/'status.json',{'status':'complete','completed_utc':now(),
            'elapsed_seconds':round(time.time()-started,2),'output_sha256':hashes})
    except Exception as exc:
        save_json(out/'status.json',{'status':'failed','updated_utc':now(),'error':str(exc)})
        raise
    finally:
        if router:router.uninstall()
        del model,engine,router;cleanup()
    save_json(STUDY/'INFERENCE_RELEASED.json',{'released':True,'completed_utc':now()})


if __name__=='__main__':main()
