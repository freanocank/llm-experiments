"""Five separately counted technical prefills, with immediate KV clones."""
import gc
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
FIRST=ROOT/'results/support_mechanism_20261016'
spec=importlib.util.spec_from_file_location('cache_audit_base',FIRST/'code/run.py')
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
import torch
import transformers
from transformers import AutoTokenizer,AutoModelForCausalLM
from _run_guard import prepare_run,finish_run,_save
from _readout import atomic_write_jsonl


def main():
    design=json.loads((HERE/'frozen/design.json').read_text())
    assert json.loads((HERE/'evidence/independent_verification.json').read_text())['status']=='passed'
    main_rows={r['record_id']:r for r in base.read(HERE/'runs/qwen7b_base_plain/records.jsonl')}
    specs=[dict(record_id='native_A',target='baseline_A_native'),
           dict(record_id='native_B',target='baseline_B_native'),
           dict(record_id='span28_forward',target='span_b28_forward'),
           dict(record_id='span28_reverse',target='span_b28_reverse'),
           dict(record_id='full_B_restore',target='replay_1111_rescue_B')]
    output=HERE/'audit/cache_prefills.jsonl'
    assert not output.exists(),'Do not overwrite or automatically repeat the cache audit'
    bank={key:torch.load(HERE/'runs/qwen7b_base_plain/tensors'/f'baseline_{key}.pt',weights_only=True)
          for key in ['A_native','B_native']}
    settings=dict(kind='five technical prefills; zero generated tokens',dtype='bfloat16',device='mps',backend='sdpa',
        torch=torch.__version__,transformers=transformers.__version__,
        frozen_design_sha256=base.file_sha(HERE/'frozen/design.json'),
        main_records_sha256=base.file_sha(HERE/'runs/qwen7b_base_plain/records.jsonl'),
        source_tensor_sha256={key:base.file_sha(HERE/'runs/qwen7b_base_plain/tensors'/f'baseline_{key}.pt') for key in bank})
    manifest=prepare_run(output,specs,design['model'],settings,__file__,key_fields=('record_id',))
    _save(HERE/'audit/cache_status.json',dict(status='running',expected_technical_prefills=5,generated_tokens=0))
    torch.set_num_threads(4)
    tok=AutoTokenizer.from_pretrained(design['model'],local_files_only=True)
    model=AutoModelForCausalLM.from_pretrained(design['model'],dtype=torch.bfloat16,
        attn_implementation='sdpa',local_files_only=True,low_cpu_mem_usage=True).to('mps').eval()
    rows=[]
    cache_bank={}
    with torch.inference_mode():
        for case in specs:
            r=main_rows[case['target']]
            n=len(r['prompt_token_ids'])
            mask=torch.ones((n,n),dtype=torch.bool).tril()
            if case['record_id']=='full_B_restore':
                q,k=torch.tensor(r['sentence_positions']),torch.tensor(r['demo_positions'])
                mask[q[:,None],k[None,:]]=False
            mask=mask[None,None].to('mps')
            handles=[]
            for block,layer in enumerate(model.model.layers,1):
                def masking(module,args,kwargs):
                    new=dict(kwargs)
                    new['attention_mask']=mask
                    return args,new
                handles.append(layer.self_attn.register_forward_pre_hook(masking,with_kwargs=True))
                active=case['record_id']=='full_B_restore' or case['record_id'].startswith('span28') and block==28
                if active:
                    key='A_native' if case['record_id']=='span28_reverse' else 'B_native'
                    source=bank[key]['sentence_states'][block]
                    def restore(module,args,output,vector=source):
                        value=base.tensor_of(output).clone()
                        value[0,r['sentence_positions']]=vector.to(device=value.device,dtype=value.dtype)
                        return (value,)+output[1:] if isinstance(output,tuple) else value
                    handles.append(layer.register_forward_hook(restore))
            try:
                state=model.model(input_ids=torch.tensor([r['prompt_token_ids']],device='mps'),
                                  use_cache=True,return_dict=True)
            finally:
                for handle in handles:
                    handle.remove()
            # Clone now. No decoder call is allowed before this snapshot.
            cache={i:dict(key=layer.keys.detach().cpu().clone(),value=layer.values.detach().cpu().clone())
                   for i,layer in enumerate(state.past_key_values.layers,1)}
            norm=state.last_hidden_state[0,-1].detach().cpu().clone()
            logits=model.lm_head(state.last_hidden_state[:,-1,:])[0].float().cpu()
            capture=dict(cache=cache,final_norm=norm)
            path=HERE/'audit'/f"{case['record_id']}.pt"
            torch.save(capture,path)
            row=dict(**case,cache_layers=len(cache),cache_lengths=[v['key'].shape[-2] for v in cache.values()],
                     selected_token_id=int(logits.argmax()),selected_token=tok.decode([int(logits.argmax())]),
                     capture_sha256=base.file_sha(path),prefill_length=n,generated_tokens=0)
            rows.append(row)
            cache_bank[case['record_id']]=capture
            atomic_write_jsonl(output,rows)
            del state,logits,mask
            gc.collect()
    comparisons=[]
    for left,right in [('span28_forward','native_A'),('span28_reverse','native_B'),('full_B_restore','native_B')]:
        a,b=cache_bank[left],cache_bank[right]
        kv_equal=all(torch.equal(a['cache'][i][k],b['cache'][i][k]) for i in range(1,29) for k in ['key','value'])
        comparisons.append(dict(left=left,right=right,all_28_key_value_pairs_equal=kv_equal,
                                final_norm_equal=torch.equal(a['final_norm'],b['final_norm'])))
    passed=all(c['all_28_key_value_pairs_equal'] and c['final_norm_equal'] for c in comparisons)
    passed=passed and all(r['cache_layers']==28 and all(n==177 for n in r['cache_lengths']) for r in rows)
    finish_run(manifest,rows)
    result=dict(status='passed' if passed else 'failed',technical_prefills=5,generated_tokens=0,
                comparisons=comparisons,raw_records_sha256=base.file_sha(output))
    _save(HERE/'evidence/prefill_cache_audit.json',result)
    _save(HERE/'audit/cache_status.json',dict(status='complete' if passed else 'failed',technical_prefills=5,generated_tokens=0))
    print(json.dumps(result,ensure_ascii=False))
    if not passed:
        raise SystemExit(1)


if __name__=='__main__':
    main()
