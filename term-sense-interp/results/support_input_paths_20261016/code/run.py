"""SDPA prefill-edge interventions; preserve first-token and raw state evidence."""
import gc
import importlib.util
import json
import os
import platform
import sys
import time
import traceback
from datetime import datetime,timezone
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
FIRST=ROOT/'results/support_mechanism_20261016'
spec=importlib.util.spec_from_file_location('support_prior_runner',FIRST/'code/run.py')
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
import torch
import transformers
from transformers import AutoModelForCausalLM,AutoTokenizer
from transformers.models.qwen2 import modeling_qwen2
from transformers.integrations import sdpa_attention
from _run_guard import prepare_run,finish_run,_save
from _readout import atomic_write_jsonl


def main():
    design=json.loads((HERE/'frozen/design.json').read_text())
    for category,folder in [('source',ROOT),('data',HERE/'frozen'),('code',HERE/'code')]:
        for name,digest in design[category+'_sha256'].items():
            assert base.file_sha(folder/name)==digest
    records=base.read(HERE/'frozen/records.jsonl')
    run=HERE/'runs/qwen7b_base_plain'
    output=run/'records.jsonl'
    tensors=run/'tensors'
    tensors.mkdir(parents=True,exist_ok=True)
    settings=dict(design_sha256=base.file_sha(HERE/'frozen/design.json'),
        torch=torch.__version__,transformers=transformers.__version__,platform=platform.platform(),
        backend=design['backend'],dtype=design['dtype'],device=design['device'],max_new_tokens=8,
        algorithm='manual raw greedy cached; prefill-only SDPA explicit causal bool mask',
        mask_true_is_allowed=True,add_special_tokens=False,final_norm_once=True,
        helper_sha256={n:base.file_sha(ROOT/'scripts'/n) for n in ['_readout.py','_run_guard.py']},
        implementation_sha256={str(p):base.file_sha(p) for p in [Path(modeling_qwen2.__file__),Path(sdpa_attention.__file__)]})
    manifest=prepare_run(output,records,design['model'],settings,__file__,key_fields=('record_id',))
    rows=base.read(output) if output.exists() else []
    done={r['record_id'] for r in rows}
    old={r['record_id']:r for r in base.read(FIRST/'runs/qwen7b_base_plain/records.jsonl')}
    started=time.time()
    def status(stage,**extra):
        _save(HERE/'status.json',dict(status=stage,pid=os.getpid(),completed_units=len(rows),expected_units=design['generation_units'],
            elapsed_seconds=round(time.time()-started,2),updated_utc=datetime.now(timezone.utc).isoformat(),**extra))
    try:
        torch.set_num_threads(4)
        status('loading_model')
        print(f"Existing Qwen2.5-7B Base; {design['generation_units']} frozen generations; SDPA locked",flush=True)
        tok=AutoTokenizer.from_pretrained(design['model'],local_files_only=True)
        model=AutoModelForCausalLM.from_pretrained(design['model'],dtype=torch.bfloat16,
            attn_implementation='sdpa',local_files_only=True,low_cpu_mem_usage=True).to(design['device']).eval()
        assert model.config._attn_implementation=='sdpa' and len(model.model.layers)==28
        for record in records:
            rid=record['record_id']
            if rid in done:
                continue
            start=time.time()
            n=len(record['prompt_token_ids'])
            neutral=torch.ones((n,n),dtype=torch.bool).tril()
            blocked=neutral.clone()
            if record['mode']=='mask':
                q=torch.tensor(record['query_positions'],dtype=torch.long)
                k=torch.tensor(record['key_positions'],dtype=torch.long)
                blocked[q[:,None],k[None,:]]=False
            assert bool(blocked.any(-1).all()) and not bool(blocked.triu(1).any())
            neutral_gpu=neutral[None,None].to(design['device'])
            blocked_gpu=blocked[None,None].to(design['device'])
            layer_set=set(record.get('masked_layers',[]))
            handles=[]
            mask_calls={}
            heads={}
            head_calls={}
            region_states={}
            region_calls={}
            for block,layer in enumerate(model.model.layers,1):
                if record['mode']!='native':
                    def change_mask(module,args,kwargs,number=block):
                        assert module.config._attn_implementation=='sdpa'
                        assert kwargs['hidden_states'].shape[1]==n
                        mask_calls[number]=mask_calls.get(number,0)+1
                        kwargs=dict(kwargs)
                        kwargs['attention_mask']=blocked_gpu if number in layer_set else neutral_gpu
                        return args,kwargs
                    handles.append(layer.self_attn.register_forward_pre_hook(change_mask,with_kwargs=True))
                def head_input(module,args,number=block):
                    head_calls[number]=head_calls.get(number,0)+1
                    value=args[0][0,-1].detach().cpu().clone()
                    assert value.numel()==3584
                    heads[number]=value.reshape(28,128)
                handles.append(layer.self_attn.o_proj.register_forward_pre_hook(head_input))
                if record.get('save_full_region'):
                    def region_snapshot(module,args,output,number=block):
                        region_calls[number]=region_calls.get(number,0)+1
                        region_states[number]=base.tensor_of(output)[0,record['query_positions']].detach().cpu().clone()
                    handles.append(layer.register_forward_hook(region_snapshot))
            removal=[]
            def prefill_done(module,args,output):
                for handle in handles:
                    handle.remove()
                removal[0].remove()
            removal.append(model.model.register_forward_hook(prefill_done))
            try:
                row,capture=base.generate(model,tok,record,design,capture_all=True)
            finally:
                for handle in handles+removal:
                    handle.remove()
            assert len(head_calls)==28 and all(x==1 for x in head_calls.values())
            if record['mode']!='native':
                assert len(mask_calls)==28 and all(x==1 for x in mask_calls.values())
            if record.get('save_full_region'):
                assert len(region_calls)==28 and all(x==1 for x in region_calls.values())
            row.update(mask_hook_calls=mask_calls,head_hook_calls=head_calls,region_hook_calls=region_calls,
                       blocked_edge_count=int((neutral & ~blocked).sum()),
                       selected_mask_layers=sorted(layer_set),prefill_only=True)
            capture.update(head_inputs=heads,neutral_mask=neutral,blocked_mask=blocked,full_region_states=region_states)
            if record['family']=='path' and record['condition']=='native':
                baseline=old[record['source_record_id']]
                row['historical_exact_first']=(row['first']==baseline['first'])
                row['historical_exact_prefix']=(row['generated_token_ids']==baseline['generated_token_ids'])
            if record['mode']=='neutral':
                baseline=next(r for r in rows if r['record_id']==record.get('native_baseline_id',record['label']+'__native'))
                errors=[abs(row['first'][k]-baseline['first'][k]) for k in ['everyday_logit','gaming_logit']]
                row['neutral_candidate_max_abs_error']=max(errors)
                row['neutral_margin_abs_error']=abs(row['first']['margin']-baseline['first']['margin'])
                row['neutral_same_first_token']=row['first']['selected_token_id']==baseline['first']['selected_token_id']
            path=tensors/f'{rid}.pt'
            torch.save(capture,path)
            row.update(tensor_sha256=base.file_sha(path),elapsed_seconds=round(time.time()-start,3))
            rows.append(row)
            done.add(rid)
            atomic_write_jsonl(output,rows)
            status('running',latest_record_id=rid)
            print(f"{len(rows):03d}/{design['generation_units']} {rid}: {row['first']['selected_token']} margin={row['first']['margin']:+.4f}",flush=True)
            if record['family']=='path' and record['condition']=='native':
                assert row['historical_exact_first'] and row['historical_exact_prefix']
            if record['mode']=='neutral':
                assert row['neutral_same_first_token']
                assert row['neutral_candidate_max_abs_error']<=design['checks']['neutral_candidate_max_abs_error']
                assert row['neutral_margin_abs_error']<=design['checks']['neutral_margin_max_abs_error']
            del capture,heads,region_states,neutral_gpu,blocked_gpu
            gc.collect()
        finish_run(manifest,rows)
        status('complete')
        print(f"COMPLETE {len(rows)}/{design['generation_units']}",flush=True)
    except BaseException as exc:
        status('failed',error=repr(exc),traceback=traceback.format_exc())
        raise


if __name__=='__main__':
    main()
