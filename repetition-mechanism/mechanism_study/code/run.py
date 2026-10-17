"""Run one model at a time, only after the source task's explicit release."""
from __future__ import annotations

import argparse
import json
import os
import platform
import time

from common import ROOT, digest, load_jsonl, now, require_release, save_json

os.environ.setdefault('HF_HUB_OFFLINE','1')
os.environ.setdefault('TOKENIZERS_PARALLELISM','false')
os.environ.setdefault('PYTHONDONTWRITEBYTECODE','1')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--family',choices=['base','instruct','all'],default='all')
    args=parser.parse_args()
    manifest=json.loads((ROOT/'source_manifest.json').read_text())
    release=require_release(manifest['source_dir'])
    for name,entry in manifest['files'].items():
        assert digest(ROOT/'frozen'/name)==entry['sha256'],name
    assert digest(ROOT/'frozen/probes.jsonl')==manifest['probes_sha256']
    assert digest(ROOT/'PLAN.md')==manifest['plan_sha256'],'Registered plan changed after freeze'

    import torch
    import transformers
    from transformers import AutoModelForCausalLM,AutoTokenizer
    from engine import Engine,cleanup
    from experiments import observe,stopping_patches,loop_history

    torch.set_num_threads(4)
    torch.manual_seed(0)
    rows=load_jsonl(ROOT/'frozen/behavior_observations.jsonl')
    specs=load_jsonl(ROOT/'frozen/probes.jsonl')
    audit=load_jsonl(ROOT/'behavior_audit.jsonl')
    model_plan=json.loads((ROOT/'frozen/source_model_plan.json').read_text())
    families=['base','instruct'] if args.family=='all' else [args.family]
    for family in families:
        run_dir=ROOT/'runs'/family
        if run_dir.exists():
            raise RuntimeError(f'Existing run {run_dir}; inspect rather than overwrite or silently resume.')
        (run_dir/'vectors').mkdir(parents=True)
        config=model_plan['variants'][f'qwen7b_{family}_plain']
        from pathlib import Path
        path=Path(config['model_path'])
        identity=config['source_model_identity']
        for name,sha in identity['model_config_tokenizer_sha256'].items():
            assert digest(path/name)==sha,f'Model config drift: {name}'
        for name,expected in identity['weight_file_stats'].items():
            p=path/name
            assert [str(p.resolve()),p.stat().st_size,p.stat().st_mtime_ns]==expected,f'Weight identity drift: {name}'
        local_source=Path(transformers.__file__).parent/'models/qwen2/modeling_qwen2.py'
        run_plan={'family':family,'created_utc':now(),'release':release,
            'source_manifest_sha256':digest(ROOT/'source_manifest.json'),
            'plan_sha256':digest(ROOT/'PLAN.md'),
            'code_sha256':{p.name:digest(p) for p in (ROOT/'code').glob('*.py')},
            'model_path':str(path),'model_identity':identity,
            'weight_identity_limit':'Configuration files hashed; weight blobs checked by resolved path, size, mtime, not full content hashing.',
            'torch':torch.__version__,'transformers':transformers.__version__,
            'modeling_source_sha256':digest(local_source),'platform':platform.platform(),
            'device':'mps','dtype':'bfloat16','training':False,'eos':[151643,151645],
            'decoder':'manual raw-logit greedy; no repeat penalty; cached suffix for answer probes; full prefill for constructed loop histories'}
        save_json(run_dir/'run_manifest.json',run_plan)
        started=time.time(); operations=[0]
        def progress(stage,key):
            operations[0]+=1
            save_json(run_dir/'status.json',{'status':'running','pid':os.getpid(),
                'family':family,'stage':stage,'current':key,'operations_started':operations[0],
                'updated_utc':now(),'elapsed_seconds':round(time.time()-started,2)})
            print(f'{family} {stage} {key}',flush=True)
        model=engine=None
        try:
            progress('loading_model',str(path))
            tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
            model=AutoModelForCausalLM.from_pretrained(path,dtype=torch.bfloat16,
                local_files_only=True,low_cpu_mem_usage=True).to('mps').eval()
            engine=Engine(model,tok)
            assert engine.n_layers==28 and model.config.hidden_size==3584
            selected=[r for r in rows if r['family']==family]
            selected_specs=[s for s in specs if s['family']==family]
            states,obs=observe(engine,selected,selected_specs,run_dir,progress)
            stopping_patches(engine,selected,selected_specs,states,obs,run_dir,progress)
            loop_history(engine,selected,audit,run_dir,progress)
            del states,obs
            outputs={p.name:digest(p) for p in run_dir.glob('*.jsonl')}
            vector_files=list((run_dir/'vectors').glob('*.pt'))
            save_json(run_dir/'vector_manifest.json',{p.name:digest(p) for p in vector_files})
            save_json(run_dir/'status.json',{'status':'complete','pid':os.getpid(),
                'family':family,'completed_utc':now(),'elapsed_seconds':round(time.time()-started,2),
                'output_sha256':outputs,'vector_count':len(vector_files),
                'vector_manifest_sha256':digest(run_dir/'vector_manifest.json')})
            print(f'COMPLETE {family}',flush=True)
        except Exception as exc:
            save_json(run_dir/'status.json',{'status':'failed','pid':os.getpid(),'family':family,
                'error':f'{type(exc).__name__}: {exc}','updated_utc':now()})
            raise
        finally:
            del engine,model
            cleanup()
    save_json(ROOT/'runs/INFERENCE_RELEASED.json',{'released':True,'completed_utc':now(),
        'families':families,'reason':'All requested model runs returned and model memory cleanup completed.'})


if __name__=='__main__':
    main()
