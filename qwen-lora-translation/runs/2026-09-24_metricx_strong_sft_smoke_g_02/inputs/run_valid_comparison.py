#!/usr/bin/env python3
"""Generate all 200 validation records for original Qwen and the selected SFT.

Development preview only: validation selected the SFT checkpoint. No test or
challenge generation, gradient updates, reward optimization, or API calls.
"""
import argparse
import gc
import json
import os
from pathlib import Path
import shutil
import time
import traceback

os.environ.setdefault('HF_HUB_OFFLINE','1')
os.environ.setdefault('TRANSFORMERS_OFFLINE','1')
os.environ.setdefault('TOKENIZERS_PARALLELISM','false')

import mlx.core as mx
import numpy as np
from transformers import AutoTokenizer
from mlx_vlm.utils import load_model
from mlx_vlm.trainer.utils import apply_lora_layers
from sft_support import Recorder, read_jsonl, sha, write_json


def generate(model, tokenizer, tokens, max_tokens):
    cache=model.language_model.make_cache()
    x=mx.array([tokens],dtype=mx.int32)
    output=[];stop=None;start=time.monotonic()
    for _ in range(max_tokens):
        logits=model.language_model(x,cache=cache).logits
        token=int(mx.argmax(logits[0,-1]).item())
        if token in (248044,248046):
            stop=token
            break
        output.append(token)
        x=mx.array([[token]],dtype=mx.int32)
    return {'raw_text':tokenizer.decode(output,skip_special_tokens=False),
            'generated_token_ids':output,'output_tokens':len(output),
            'stop_reason':'eos' if stop is not None else 'max_tokens',
            'stop_token_id':stop,'seconds':time.monotonic()-start}


def run(args,rec):
    experiment=Path(__file__).resolve().parents[1]
    package=experiment/'data/prepared/ek2-real-v0.1'
    train_run=experiment/'runs/2026-09-22_sft_01'
    selected=json.loads((train_run/'outputs/result.json').read_text())
    assert selected['status']=='PASS' and selected['selected_step']==1006
    adapter=experiment/selected['selected_adapter']
    config={'purpose':'A0/B0 DEVELOPMENT PREVIEW; not the final matrix evaluation',
            'split':'valid','records':200,'seed':42,'max_new_tokens':512,
            'decoding':'argmax, no sampling or penalties','eos_token_ids':[248044,248046],
            'cross_sample_cache_reuse':False,'prompt_condition':'direct_translation',
            'postprocessing':'strip outer whitespace only; preserve raw text and tokens',
            'arms':['base','sft'],'adapter':selected['selected_adapter'],
            'adapter_sha256':sha(adapter/'adapters.safetensors'),
            'train_run_manifest_sha256':sha(train_run/'run-manifest.json'),
            'input_sha256':sha(package/'training/sft/valid.jsonl'),
            'canonical_valid_sha256':sha(package/'canonical/valid.jsonl'),
            'template_sha256':sha(package/'prompt.json'),
            'metrics_plan':'corpus SacreBLEU zh and chrF2; paired group bootstrap, 2000 resamples, seed 42; all records, no score-based exclusion',
            'case_plan':'100 preselected source-stratified random IDs plus separately labeled metric-selected improvement/decline examples',
            'interpretation':'Validation selected the checkpoint; descriptive development evidence, not an unbiased final-test estimate.'}
    rec.freeze_code_and_environment(config)
    shutil.copyfile(__file__,rec.root/'inputs/run_valid_comparison.py')
    rec.manifest['model']=dict(json.loads((train_run/'run-manifest.json').read_text())['model'])
    rec.manifest['generation'].update(do_sample=False,temperature=0,top_p=1,seed=42,
        repetition_penalty=1,max_new_tokens=512,eos_token_ids=config['eos_token_ids'],
        other_stop_rules=[],postprocessing=config['postprocessing'])
    rec.manifest['command']=f'{os.sys.executable} scripts/run_valid_comparison.py --run-dir {args.run_dir}'
    rec.save()
    rows=read_jsonl(package/'canonical/valid.jsonl')
    exports=read_jsonl(package/'training/sft/valid.jsonl')
    prompt=json.loads((package/'prompt.json').read_text())
    assert len(rows)==len(exports)==200 and len({r['segment_id'] for r in rows})==200
    tokenizer=AutoTokenizer.from_pretrained(str(args.model_dir),local_files_only=True,trust_remote_code=False)
    prompts=[]
    for r,e in zip(rows,exports):
        assert e['messages'][-1]['content']==r['target']
        messages=e['messages'][:-1]
        tokens=tokenizer.apply_chat_template(messages,tokenize=True,return_dict=False,add_generation_prompt=True,**prompt['chat_template_kwargs'])
        assert len(tokens)==r['tokens']['prefix']
        prompts.append({'segment_id':r['segment_id'],'group_id':r['leakage_group_id'],
                        'messages':messages,'tokens':tokens})
    with (rec.root/'inputs/prompts.local.jsonl').open('x') as f:
        for p in prompts:f.write(json.dumps(p,ensure_ascii=False)+'\n')
    # Proportional allocation by module/source length, frozen before generation.
    strata={}
    for r in rows:
        words=r['annotation']['source_words'];bucket='short' if words<=20 else 'medium' if words<=60 else 'long'
        strata.setdefault((r['module'],bucket),[]).append(r['segment_id'])
    quotas={k:len(v)//2 for k,v in strata.items()}
    for k in sorted(strata,key=lambda k:(-(len(strata[k])/2-quotas[k]),k))[:100-sum(quotas.values())]:quotas[k]+=1
    rng=np.random.default_rng(42)
    sample=[str(x) for k in sorted(strata) for x in rng.choice(strata[k],size=quotas[k],replace=False)]
    write_json(rec.root/'inputs/review_sample_ids.json',{'ids':sample,'count':len(sample),'allocation':'module x source word-count; proportional largest remainder; seed42; pre-output'})
    expected='5fb9acd0246866381cf8c5c354c6db1019f6498eec4ccb4f5edcc71ffeacb2db'
    assert sha(args.model_dir/'model.safetensors')==expected
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    rec.event('inputs_verified',records=200,groups=len({p['group_id'] for p in prompts}),review_sample=len(sample))
    counts={}
    for arm in config['arms']:
        model=load_model(args.model_dir,lazy=False,strict=True,trust_remote_code=False)
        if arm=='sft':model=apply_lora_layers(model,str(adapter))
        model.eval();counts[arm]={'ok':0,'exceptions':0,'caps':0};consecutive_errors=0
        rec.event('arm_started',arm=arm)
        with (rec.root/f'outputs/{arm}.local.jsonl').open('x') as f:
            for index,p in enumerate(prompts,1):
                result={'arm':arm,'index':index,'segment_id':p['segment_id'],'group_id':p['group_id'],'prompt_tokens':len(p['tokens'])}
                try:
                    result.update(generate(model,tokenizer,p['tokens'],512),status='ok')
                    counts[arm]['ok']+=1;counts[arm]['caps']+=result['stop_reason']=='max_tokens';consecutive_errors=0
                except Exception as error:
                    result.update(status='exception',raw_text='',error=type(error).__name__,message=str(error))
                    counts[arm]['exceptions']+=1;consecutive_errors+=1
                f.write(json.dumps(result,ensure_ascii=False)+'\n');f.flush()
                if index==1 or index%10==0:rec.event('generation',arm=arm,done=index,total=200,**counts[arm],peak_metal_gb=mx.get_peak_memory()/1e9)
                if consecutive_errors>=3:raise RuntimeError('Three consecutive generation failures; stopping for diagnosis')
        del model;gc.collect();mx.clear_cache()
    assert sha(args.model_dir/'model.safetensors')==expected
    assert sha(adapter/'adapters.safetensors')==config['adapter_sha256']
    result={'status':'COMPLETE','records_per_arm':200,'counts':counts,'training_updates':0,
            'test_and_challenge_generation':'NOT_RUN','scope':config['purpose'],'peak_metal_gb':mx.get_peak_memory()/1e9}
    write_json(rec.root/'outputs/completion.json',result)
    rec.event('complete',**result)
    rec.finish('complete','GENERATION_COMPLETE_SCORING_PENDING')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-dir',type=Path,required=True)
    p.add_argument('--model-dir',type=Path,default=Path.home()/'Models/mlx/Qwen3.5-4B-MLX-4bit')
    args=p.parse_args();rec=Recorder(args.run_dir)
    try:run(args,rec)
    except BaseException as e:
        (rec.root/'logs/failure.txt').write_text(traceback.format_exc());rec.event('failed',error=type(e).__name__,message=str(e))
        rec.finish('failed','NOT_PASSED');raise

if __name__=='__main__':main()
