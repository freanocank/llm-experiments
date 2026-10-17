"""Registered repeat-history blocking, layer groups, and position restoration."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import shutil
import sys
import time

STUDY=Path(__file__).resolve().parents[1]
ROOT=STUDY.parent
sys.path.insert(0,str(ROOT/'code'))
from common import EOS,append_row,digest,load_jsonl,longest_cycle,now,save_json,save_jsonl
from engine import Engine,cleanup,metrics
from routing import AttentionRouter,GROUPS,SEEDS
import torch
import transformers
from transformers import AutoModelForCausalLM,AutoTokenizer


@torch.inference_mode()
def anchor(engine,cache,token):
    return engine.model.model(input_ids=torch.tensor([[token]],device='mps'),
        past_key_values=copy.deepcopy(cache),use_cache=True,return_dict=True)


@torch.inference_mode()
def generate(engine,state,unit,history=None,max_new=48):
    ids,trace=[],[]
    stop='max_new_tokens'
    for step in range(max_new):
        logits=engine.model.lm_head(state.last_hidden_state[:,-1,:])[0].float().cpu()
        assert torch.isfinite(logits).all()
        lp=logits.log_softmax(-1)
        token=int(logits.argmax());expected=unit[step%len(unit)]
        ids.append(token)
        trace.append({'step':step,'id':token,'token':engine.tok.decode([token]),
            'logprob':float(lp[token]),'original_cycle_expected_id':expected,
            'original_cycle_expected_probability':float(lp[expected].exp()),
            'eos_probability':float(lp[sorted(EOS)].exp().sum())})
        if token in EOS:
            stop='eos';break
        if step+1==max_new:break
        if history is not None:history.append(token)
        cache=state.past_key_values
        del state
        state=engine.model.model(input_ids=torch.tensor([[token]],device='mps'),
            past_key_values=cache,use_cache=True,return_dict=True)
    matched=0
    for i,t in enumerate(ids):
        if t!=unit[i%len(unit)]:break
        matched+=1
    cycle=longest_cycle(ids)
    if cycle:cycle['unit_text']=engine.tok.decode(cycle['unit_token_ids'])
    return {'generated_token_ids':ids,'gen':engine.tok.decode(ids,skip_special_tokens=True),
        'trace':trace,'stop_reason':stop,'same_cycle_prefix_tokens':matched,
        'deviated':matched<len(ids),'exact_cycle':cycle,'max_new_tokens':max_new}


def main():
    out=STUDY/'runs';frozen=STUDY/'frozen'
    out.mkdir(parents=True,exist_ok=True);frozen.mkdir(exist_ok=True)
    if (out/'run_manifest.json').exists():raise RuntimeError('Refuse to overwrite existing run')
    parent=json.loads((ROOT/'delivery_manifest.json').read_text())
    required=['frozen/behavior_observations.jsonl','frozen/source_model_plan.json',
              'behavior_audit.jsonl','code/common.py','code/engine.py']
    for name in required:assert digest(ROOT/name)==parent['files'][name],name
    rows=load_jsonl(ROOT/'frozen/behavior_observations.jsonl')
    case_ids=[f'qwen7b_instruct_plain__{term}__shots{s}' for term,s in
              [('craft',8),('craft',0),('craft',1),('support',0)]]
    by_id={r['record_id']:r for r in rows}
    audit={a['source_id']:a['exact_cycle'] for a in load_jsonl(ROOT/'behavior_audit.jsonl')}
    cases=[dict(record=by_id[rid],cycle=audit[rid]) for rid in case_ids]
    save_jsonl(frozen/'inputs.jsonl',cases)
    for name in ['run.py','routing.py']:shutil.copy2(STUDY/'code'/name,frozen/name)
    shutil.copy2(STUDY/'PLAN.md',frozen/'PLAN.md')
    plan=json.loads((ROOT/'frozen/source_model_plan.json').read_text())['variants']['qwen7b_instruct_plain']
    path=Path(plan['model_path']);identity=plan['source_model_identity']
    for name,sha in identity['model_config_tokenizer_sha256'].items():assert digest(path/name)==sha,name
    for name,expected in identity['weight_file_stats'].items():
        p=path/name
        assert [str(p.resolve()),p.stat().st_size,p.stat().st_mtime_ns]==expected,name
    manifest={'created_utc':now(),'model_path':str(path),'identity':identity,
        'parent_delivery_sha256':digest(ROOT/'delivery_manifest.json'),
        'required_parent_sources_sha256':{n:digest(ROOT/n) for n in required},
        'parent_layout_note':'Prior derived tables/docs were reorganized after delivery. This run checks the unchanged raw inputs, audit, model identity source and shared inference helpers, not obsolete report paths.',
        'frozen_sha256':{p.name:digest(p) for p in frozen.iterdir() if p.is_file()},
        'shared_code_sha256':{n:digest(ROOT/'code'/n) for n in ['common.py','engine.py']},
        'torch':torch.__version__,'transformers':transformers.__version__,
        'attention_source_sha256':digest(transformers.models.qwen2.modeling_qwen2.__file__),
        'groups':GROUPS,'seeds':SEEDS,'cases':case_ids,'copies':4,'window':48,
        'device':'mps','dtype':'bfloat16','decoder':'raw greedy with native EOS',
        'control':'exact blocked-position counts; excludes current token and position zero'}
    save_json(out/'run_manifest.json',manifest)
    start=time.time();model=engine=router=None
    def progress(stage,key):
        save_json(out/'status.json',{'status':'running','stage':stage,'current':key,
            'pid':os.getpid(),'elapsed_seconds':round(time.time()-start,2),'updated_utc':now()})
        print(stage,key,flush=True)
    try:
        torch.set_num_threads(4);torch.manual_seed(0)
        progress('loading',str(path))
        tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
        model=AutoModelForCausalLM.from_pretrained(path,dtype=torch.bfloat16,
            local_files_only=True,low_cpu_mem_usage=True).to('mps').eval()
        assert model.config._attn_implementation=='sdpa'
        assert len(model.model.layers)==28 and model.config.num_attention_heads==28
        engine=Engine(model,tok);router=AttentionRouter();router.install()
        for item in cases:
            row,cycle=item['record'],item['cycle'];rid=row['record_id']
            onset=cycle['start']+4*cycle['period'];unit=cycle['unit_token_ids']
            loop_start=len(row['prompt_token_ids'])+cycle['start']
            suffix=row['generated_token_ids'][:onset]
            assert len(suffix)+len(unit)<=len(row['generated_token_ids'])
            assert 4*len(unit)-1+47<loop_start
            progress('cache',rid)
            state,_,_=engine.state(row['prompt_token_ids'],suffix[:-1])
            cache=state.past_key_values;cache_len=cache.get_seq_length();del state
            newline_ids={t for t in set(row['prompt_token_ids']+row['generated_token_ids'])
                         if '\n' in tok.decode([t])}
            baseline_logits=baseline=None
            for mode in ['native','transparent','zero_mask']:
                progress('calibration',rid+'__'+mode)
                history=row['prompt_token_ids']+suffix
                with torch.inference_mode(),router.use(mode,GROUPS['all'],loop_start,len(unit),
                        observe=mode=='transparent',history_ids=history,newline_ids=newline_ids) as setting:
                    state=anchor(engine,cache,suffix[-1])
                    logits=model.lm_head(state.last_hidden_state[:,-1,:])[0].float().cpu()
                    output=generate(engine,state,unit,history if mode=='transparent' else None)
                assert cache.get_seq_length()==cache_len
                error=None
                if mode=='native':
                    assert output['generated_token_ids']==row['generated_token_ids'][onset:onset+48],rid
                    baseline_logits,baseline=logits.clone(),output
                else:
                    error=float((logits-baseline_logits).abs().max())
                    assert output['generated_token_ids']==baseline['generated_token_ids'],(rid,mode,'calibration sequence drift')
                    if mode=='transparent':assert error==0,(rid,mode,error)
                append_row(out/'calibrations.jsonl',dict(record_id=rid,mode=mode,onset=onset,
                    loop_start=loop_start,period=len(unit),max_abs_logit_error=error,
                    next=metrics(logits,tok),routing=router.summary(setting),**output))
                del state,logits
                if mode=='transparent':
                    torch.save(router.observed,out/(rid+'__attention.pt'))
                    router.observed=[]
            designs=[]
            for group in GROUPS:
                designs.extend([(group,'loop',None),(group,'prefix_recent',None)])
                designs.extend((group,'prefix_random',seed) for seed in SEEDS)
            designs += [('all','restore_phase',None)]+[('all','restore_random',seed) for seed in SEEDS]
            for group,mode,seed in designs:
                key=f'{rid}__{group}__{mode}'+(f'_{seed}' if seed else '')
                progress('intervention',key)
                with torch.inference_mode(),router.use(mode,GROUPS[group],loop_start,len(unit),seed) as setting:
                    state=anchor(engine,cache,suffix[-1])
                    logits=model.lm_head(state.last_hidden_state[:,-1,:])[0].float().cpu()
                    output=generate(engine,state,unit)
                assert cache.get_seq_length()==cache_len
                assert all(n==len(output['generated_token_ids']) for n in setting['calls'].values())
                append_row(out/'trials.jsonl',dict(trial_id=key,record_id=rid,term=row['term'],shots=row['shots'],
                    group=group,mode=mode,seed=seed,onset=onset,period=len(unit),loop_start=loop_start,
                    next=metrics(logits,tok),routing=router.summary(setting),**output))
                del state,logits
                cleanup()
            del cache,baseline_logits
            cleanup()
        print('COMPLETE',flush=True)
        hashes={p.name:digest(p) for p in out.iterdir() if p.suffix in {'.jsonl','.pt'}}
        save_json(out/'status.json',{'status':'complete','completed_utc':now(),
            'elapsed_seconds':round(time.time()-start,2),'output_sha256':hashes})
    except Exception as exc:
        save_json(out/'status.json',{'status':'failed','updated_utc':now(),
            'error':f'{type(exc).__name__}: {exc}'})
        raise
    finally:
        if router:router.uninstall()
        del router,engine,model
        cleanup()
    save_json(STUDY/'INFERENCE_RELEASED.json',{'released':True,'completed_utc':now()})


if __name__=='__main__':main()
