import gc
import hashlib
import importlib.util
import json
import os
import platform
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
FIRST=ROOT/'results/support_mechanism_20261016'
sys.path.insert(0,str(ROOT/'scripts'))
spec=importlib.util.spec_from_file_location('support_first_batch_runner',FIRST/'code/run.py')
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
import torch
import transformers
from transformers import AutoTokenizer,AutoModelForCausalLM
from _run_guard import prepare_run,finish_run,_save
from _readout import atomic_write_jsonl


def main():
    design=json.loads((HERE/'frozen/design.json').read_text())
    for category,folder in [('first_batch',FIRST),('data',HERE/'frozen'),('code',HERE/'code')]:
        for name,digest in design[category+'_sha256'].items():
            assert base.file_sha(folder/name)==digest
    observations=base.read(HERE/'frozen/observations.jsonl')
    patches=base.read(HERE/'frozen/patches.jsonl')
    all_specs=observations+patches
    old={r['record_id']:r for r in base.read(FIRST/'runs/qwen7b_base_plain/records.jsonl')}
    run=HERE/'runs/qwen7b_base_plain'
    tensors=run/'tensors'
    tensors.mkdir(parents=True,exist_ok=True)
    output=run/'records.jsonl'
    torch.set_num_threads(4)
    settings=dict(design_sha256=base.file_sha(HERE/'frozen/design.json'),
        dtype=design['dtype'],device=design['device'],max_new_tokens=8,raw_greedy=True,
        add_special_tokens=False,final_norm_once=True,torch=torch.__version__,
        transformers=transformers.__version__,platform=platform.platform(),
        helper_sha256={n:base.file_sha(ROOT/'scripts'/n) for n in ['_readout.py','_run_guard.py']},
        mps_high_watermark=os.environ['PYTORCH_MPS_HIGH_WATERMARK_RATIO'],
        mps_low_watermark=os.environ['PYTORCH_MPS_LOW_WATERMARK_RATIO'])
    manifest=prepare_run(output,all_specs,design['model'],settings,__file__,key_fields=('record_id',))
    rows=base.read(output) if output.exists() else []
    done={r['record_id'] for r in rows}
    started=time.time()
    def status(stage,**extra):
        _save(HERE/'status.json',dict(status=stage,pid=os.getpid(),completed_units=len(rows),
             expected_units=298,elapsed_seconds=round(time.time()-started,2),
             updated_utc=datetime.now(timezone.utc).isoformat(),**extra))
    try:
        status('loading_model')
        print('Loading existing local model; 298 frozen generation units',flush=True)
        tok=AutoTokenizer.from_pretrained(design['model'],local_files_only=True)
        model=AutoModelForCausalLM.from_pretrained(design['model'],dtype=torch.bfloat16,
               local_files_only=True,low_cpu_mem_usage=True).to(design['device']).eval()
        for record in observations:
            rid=record['record_id']
            if rid in done:
                continue
            start=time.time()
            row,capture=base.generate(model,tok,record,design,capture_all=True)
            original_capture=torch.load(FIRST/'runs/qwen7b_base_plain/tensors'/f'{rid}.pt',weights_only=True)
            row['baseline_exact_first_batch']=(row['first']==old[rid]['first'] and
                row['generated_token_ids']==old[rid]['generated_token_ids'] and
                all(torch.equal(v,original_capture[k]) for k,v in capture.items()))
            if not row['baseline_exact_first_batch']:
                raise RuntimeError('Repeated baseline differs from the first batch')
            path=tensors/f'{rid}.pt'
            torch.save(capture,path)
            row.update(tensor_sha256=base.file_sha(path),elapsed_seconds=round(time.time()-start,3))
            rows.append(row)
            done.add(rid)
            atomic_write_jsonl(output,rows)
            status('running',latest_record_id=rid)
            print(f'{len(rows):03d}/298 {rid}: {row["gen_first_line"]}',flush=True)
            del capture,original_capture
        baselines={r['record_id']:r for r in observations}
        for patch in patches:
            rid=patch['record_id']
            if rid in done:
                continue
            start=time.time()
            key=f"b{patch['block']:02d}_{patch['component']}"
            original=torch.load(tensors/f"{patch['target_record_id']}.pt",weights_only=True)[key]
            donor=torch.load(tensors/f"{patch['source_record_id']}.pt",weights_only=True)[key]
            radius=float((donor.float()-original.float()).norm())
            if patch['kind']=='random':
                direction=torch.randn(original.shape,generator=torch.Generator().manual_seed(patch['seed']))
                vector=(original.float()+direction/direction.norm()*radius).to(original.dtype)
            else:
                vector=donor.clone()
            intended=float((vector.float()-original.float()).norm())
            if patch['kind']=='random':
                assert radius>0 and .95<=intended/radius<=1.05
            record=dict(baselines[patch['target_record_id']],record_id=rid,family='patch')
            row,capture=base.generate(model,tok,record,design,patch=patch,vector=vector)
            row.update(reference_distance=radius,intended_distance=intended,
                original_matches_saved=torch.equal(original,capture['original']),
                used_matches_planned=torch.equal(vector,capture['used']),elapsed_seconds=round(time.time()-start,3))
            if not row['original_matches_saved'] or not row['used_matches_planned']:
                raise RuntimeError('Patch baseline or donor mismatch')
            if patch['kind']=='self':
                baseline=next(r for r in rows if r['record_id']==patch['target_record_id'])
                if row['generated_token_ids']!=baseline['generated_token_ids'] or row['first']!=baseline['first']:
                    raise RuntimeError('Self patch failed exact reproduction')
            path=tensors/f'{rid}.pt'
            torch.save(capture,path)
            row['tensor_sha256']=base.file_sha(path)
            rows.append(row)
            done.add(rid)
            atomic_write_jsonl(output,rows)
            status('running',latest_record_id=rid)
            print(f"{len(rows):03d}/298 {rid}: {row['gen_first_line']} margin={row['first']['margin']:+.4f}",flush=True)
            del capture,original,donor,vector
            gc.collect()
        finish_run(manifest,rows)
        status('complete')
        print('COMPLETE: 298/298; first batch unchanged',flush=True)
    except BaseException as exc:
        status('failed',error=repr(exc),traceback=traceback.format_exc())
        raise


if __name__=='__main__':
    main()
