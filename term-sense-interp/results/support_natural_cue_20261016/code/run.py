"""Aligned sentence-state exchange and mask/rescue; strict resume controls."""
import gc
import importlib.util
import json
import os
import platform
import time
import traceback
from datetime import datetime,timezone
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
FIRST=ROOT/'results/support_mechanism_20261016'
PATHS=ROOT/'results/support_input_paths_20261016'
spec=importlib.util.spec_from_file_location('support_base_runner',FIRST/'code/run.py')
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
import torch
import transformers
from transformers import AutoModelForCausalLM,AutoTokenizer
from _run_guard import prepare_run,finish_run,_save
from _readout import atomic_write_jsonl


def main():
    design=json.loads((HERE/'frozen/design.json').read_text())
    for category,folder in [('source',ROOT),('data',HERE/'frozen'),('code',HERE/'code')]:
        for name,digest in design[category+'_sha256'].items():
            assert base.file_sha(folder/name)==digest
    specs=base.read(HERE/'frozen/records.jsonl')
    prior={r['record_id']:r for r in base.read(PATHS/'runs/qwen7b_base_plain/records.jsonl')}
    run=HERE/'runs/qwen7b_base_plain'
    output=run/'records.jsonl'
    tensors=run/'tensors'
    tensors.mkdir(parents=True,exist_ok=True)
    settings=dict(design_sha256=base.file_sha(HERE/'frozen/design.json'),
        torch=torch.__version__,transformers=transformers.__version__,platform=platform.platform(),
        dtype=design['dtype'],device=design['device'],backend='sdpa',max_new_tokens=8,
        algorithm='manual raw greedy cached; prefill-only sentence-state mediation',
        final_norm_once=True,add_special_tokens=False,
        helper_sha256={n:base.file_sha(ROOT/'scripts'/n) for n in ['_readout.py','_run_guard.py']})
    manifest=prepare_run(output,specs,design['model'],settings,__file__,key_fields=('record_id',))
    rows=base.read(output) if output.exists() else []
    by_id={r['record_id']:r for r in rows}
    def load_capture(rid):
        return torch.load(tensors/f'{rid}.pt',weights_only=True,map_location='cpu')
    def control(row,capture,known):
        if row['mode']=='baseline':
            ref=prior[row['prior_record_id']]
            assert row['first']==ref['first'] and row['generated_token_ids']==ref['generated_token_ids']
        elif row['kind']=='self' or (row['mode']=='span' and row['block']==28):
            ref=known['baseline_'+row['target_baseline']]
            assert row['first']==ref['first'] and row['generated_token_ids']==ref['generated_token_ids']
            assert torch.equal(capture['final_norm'],load_capture(ref['record_id'])['final_norm'])
        if row['record_id']=='replay_1111_rescue_B' and row['selected_positions']==row['sentence_positions']:
            ref=known['baseline_B_native']
            ref_capture=load_capture(ref['record_id'])
            assert row['first']==ref['first'] and row['generated_token_ids']==ref['generated_token_ids']
            assert torch.equal(capture['final_norm'],ref_capture['final_norm'])
            assert all(torch.equal(capture['suffix_states'][i],ref_capture['suffix_states'][i]) for i in range(1,29))
    started=time.time()
    def status(stage,**extra):
        _save(HERE/'status.json',dict(status=stage,pid=os.getpid(),completed_units=len(rows),expected_units=200,
            elapsed_seconds=round(time.time()-started,2),updated_utc=datetime.now(timezone.utc).isoformat(),**extra))
    try:
        status('validating_existing_controls')
        # Revalidate actual contents on every invocation, before any skip.
        for row in rows:
            control(row,load_capture(row['record_id']),by_id)
        torch.set_num_threads(4)
        status('loading_model')
        print('200 frozen mediation generations; equal-length A/B; SDPA locked',flush=True)
        tok=AutoTokenizer.from_pretrained(design['model'],local_files_only=True)
        model=AutoModelForCausalLM.from_pretrained(design['model'],dtype=torch.bfloat16,
            attn_implementation='sdpa',local_files_only=True,low_cpu_mem_usage=True).to(design['device']).eval()
        assert model.config._attn_implementation=='sdpa'
        bank={}
        for record in specs:
            rid=record['record_id']
            if rid in by_id:
                if record['mode']=='baseline':
                    bank[record['baseline_key']]=load_capture(rid)['sentence_states']
                continue
            start=time.time()
            n=len(record['prompt_token_ids'])
            mask_cpu=torch.ones((n,n),dtype=torch.bool).tril()
            if record['sentence_blocked']:
                q=torch.tensor(record['sentence_positions'])
                k=torch.tensor(record['demo_positions'])
                mask_cpu[q[:,None],k[None,:]]=False
            mask=mask_cpu[None,None].to(design['device'])
            handles=[]
            mask_calls={}
            patch_calls={}
            sentence_states={}
            suffix_states={}
            interventions={}
            final={}
            selected=record.get('selected_positions',[])
            relative=[record['sentence_positions'].index(i) for i in selected]
            reference=None
            if record['mode']=='replay' and record['kind'] in ['random','matched_A']:
                reference=load_capture(f"replay_{record['group_mask']}_rescue_B")['interventions']
            for block,layer in enumerate(model.model.layers,1):
                def mask_hook(module,args,kwargs,number=block):
                    assert module.config._attn_implementation=='sdpa' and kwargs['hidden_states'].shape[1]==n
                    mask_calls[number]=mask_calls.get(number,0)+1
                    new=dict(kwargs)
                    new['attention_mask']=mask
                    return args,new
                handles.append(layer.self_attn.register_forward_pre_hook(mask_hook,with_kwargs=True))
                active=(record['mode']=='replay' or record['mode']=='span' and record['block']==block)
                if active:
                    def replace(module,args,output,number=block):
                        patch_calls[number]=patch_calls.get(number,0)+1
                        original=base.tensor_of(output)
                        original_vector=original[0,selected].detach().cpu().clone()
                        radius=0.
                        if record['kind'] in ['forward','reverse','rescue_B','natural_A']:
                            vector=bank[record['source_baseline']][number][relative].clone()
                        elif record['kind']=='self':
                            vector=original_vector.clone()
                        else:
                            if record['mode']=='span':
                                source=bank[record['source_baseline']][number][relative]
                                radius=float((source.float()-original_vector.float()).norm())
                            else:
                                radius=reference[number]['distance']
                            if record['kind']=='matched_A':
                                direction=bank['A_native'][number][relative].float()-original_vector.float()
                            else:
                                direction=torch.randn(original_vector.shape,
                                    generator=torch.Generator().manual_seed(record['seed']+number))
                            if radius==0:
                                vector=original_vector.clone()
                            else:
                                assert float(direction.norm())>0
                                vector=(original_vector.float()+direction/direction.norm()*radius).to(original_vector.dtype)
                        changed=original.clone()
                        changed[0,selected]=vector.to(device=changed.device,dtype=changed.dtype)
                        keep=[i for i in range(n) if i not in set(selected)]
                        distance=float((vector.float()-original_vector.float()).norm())
                        if record['kind'] in ['random','matched_A'] and radius>0:
                            assert .95<=distance/radius<=1.05
                        interventions[number]=dict(original=original_vector,used=vector,distance=distance,
                            reference_distance=radius,nonselected_unchanged=torch.equal(original[:,keep],changed[:,keep]))
                        return (changed,)+output[1:] if isinstance(output,tuple) else changed
                    handles.append(layer.register_forward_hook(replace))
                if record['mode']=='baseline' or record.get('capture_suffix'):
                    def snapshot(module,args,output,number=block):
                        value=base.tensor_of(output)
                        if record['mode']=='baseline':
                            sentence_states[number]=value[0,record['sentence_positions']].detach().cpu().clone()
                        if record.get('capture_suffix'):
                            suffix_states[number]=value[0,record['term_answer_positions']].detach().cpu().clone()
                    handles.append(layer.register_forward_hook(snapshot))
            def norm_hook(module,args,output):
                final['value']=output[0,-1].detach().cpu().clone()
            handles.append(model.model.norm.register_forward_hook(norm_hook))
            remover=[]
            def prefill_done(module,args,output):
                for handle in handles:
                    handle.remove()
                remover[0].remove()
            remover.append(model.model.register_forward_hook(prefill_done))
            try:
                row,_=base.generate(model,tok,record,design)
            finally:
                for handle in handles+remover:
                    handle.remove()
            assert len(mask_calls)==28 and all(x==1 for x in mask_calls.values())
            assert all(x==1 for x in patch_calls.values())
            capture=dict(sentence_states=sentence_states,suffix_states=suffix_states,
                         interventions=interventions,final_norm=final['value'],attention_mask=mask_cpu)
            row.update(mask_hook_calls=mask_calls,patch_hook_calls=patch_calls,prefill_only=True)
            # Preserve any failed control in a diagnostic artifact, never mark it done.
            try:
                control(row,capture,by_id)
            except BaseException:
                torch.save(capture,run/f'failed_control_{rid}.pt')
                _save(run/f'failed_control_{rid}.json',row)
                raise
            path=tensors/f'{rid}.pt'
            torch.save(capture,path)
            row.update(tensor_sha256=base.file_sha(path),elapsed_seconds=round(time.time()-start,3))
            rows.append(row)
            by_id[rid]=row
            atomic_write_jsonl(output,rows)
            if record['mode']=='baseline':
                bank[record['baseline_key']]=sentence_states
            status('running',latest_record_id=rid)
            print(f"{len(rows):03d}/200 {rid}: {row['first']['selected_token']} {row['first']['margin']:+.4f}",flush=True)
            del capture,mask
            gc.collect()
        finish_run(manifest,rows)
        status('complete')
        print('COMPLETE 200/200',flush=True)
    except BaseException as exc:
        status('failed',error=repr(exc),traceback=traceback.format_exc())
        raise


if __name__=='__main__':
    main()
