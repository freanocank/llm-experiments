"""Post-run numerical audit of one control that failed relative norm tolerance.

Does not alter the intervention or select new candidates. Observers see its actual
before/after tensors. Saved generated tokens must equal the original trial.
"""
import json
from pathlib import Path
import sys

PILOT=Path(__file__).resolve().parents[1]
ROOT=PILOT.parent
sys.path.insert(0,str(ROOT/'code'))
from common import digest,load_jsonl,now,save_json,save_jsonl
from engine import Engine,cleanup
from components import Intervention
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer


@torch.inference_mode()
def main():
    out=PILOT/'precision_audit'
    out.mkdir(exist_ok=True)
    if (out/'summary.json').exists(): raise RuntimeError('Existing audit; do not overwrite')
    rid='qwen7b_instruct_plain__craft__shots0'
    selection=json.loads((PILOT/'results'/f'{rid}__k1024__selection.json').read_text())
    original=next(r for r in load_jsonl(PILOT/'results/loop_trials.jsonl')
                  if r['heldout']==rid and r['k']==1024 and r['arm']=='random_energy_619')
    row=next(r for r in load_jsonl(ROOT/'frozen/behavior_observations.jsonl') if r['record_id']==rid)
    plan=json.loads((PILOT/'results/run_manifest.json').read_text())
    path=Path(plan['model_path'])
    for n,h in plan['identity']['model_config_tokenizer_sha256'].items(): assert digest(path/n)==h
    torch.set_num_threads(4)
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
    model=AutoModelForCausalLM.from_pretrained(path,dtype=torch.bfloat16,
        local_files_only=True,low_cpu_mem_usage=True).to('mps').eval()
    engine=Engine(model,tok)
    onset=original['onset']
    state,_,_=engine.state(row['prompt_token_ids'],row['generated_token_ids'][:onset-1])
    cache=state.past_key_values
    del state
    random_set={int(k):v for k,v in selection['random_sets']['619'].items()}
    target={b:[c['coordinate'] for c in selection['candidates'] if c['block']==b] for b in random_set}
    handles,pending,observations,counts=[],{},[],{b:0 for b in random_set}
    try:
        with Intervention(model,selection,'random_energy',random_set):
            for block in random_set:
                module=model.model.layers[block-1].mlp.down_proj
                ti=torch.tensor(target[block],device='mps')
                ri=torch.tensor(random_set[block],device='mps')
                def before(module,inputs,block=block,ti=ti,ri=ri):
                    x=inputs[0]
                    pending[block]=(x.index_select(-1,ti).float().norm(dim=-1),
                                    x.index_select(-1,ri).clone())
                def after(module,inputs,block=block,ri=ri):
                    target_norm,old=pending.pop(block)
                    new=inputs[0].index_select(-1,ri)
                    actual=(new.float()-old.float()).norm(dim=-1)
                    vals=torch.stack([target_norm.flatten(),actual.flatten(),
                        old.float().norm(dim=-1).flatten()]).cpu().tolist()
                    assert len(vals[0])==1
                    t,a,r=[v[0] for v in vals]
                    observations.append({'block':block,'step':counts[block],
                        'target_norm':t,'actual_norm':a,'original_random_norm':r,
                        'relative_error':abs(a-t)/max(t,1e-12)})
                    counts[block]+=1
                handles.append(module.register_forward_pre_hook(before,prepend=True))
                handles.append(module.register_forward_pre_hook(after))
            state=model.model(input_ids=torch.tensor([[row['generated_token_ids'][onset-1]]],device='mps'),
                past_key_values=cache,use_cache=True,return_dict=True)
            result=engine.generate(state,96)
    finally:
        for h in handles:h.remove()
    assert result['generated_token_ids']==original['generated_token_ids'], 'Observed audit changed output'
    global_errors=[]
    for step in range(len(result['generated_token_ids'])):
        rr=[r for r in observations if r['step']==step]
        t=sum(r['target_norm']**2 for r in rr)**.5
        a=sum(r['actual_norm']**2 for r in rr)**.5
        global_errors.append({'step':step,'target_global_norm':t,'actual_global_norm':a,
                              'relative_error':abs(a-t)/max(t,1e-12)})
    save_jsonl(out/'layer_position_norms.jsonl',observations)
    save_jsonl(out/'global_position_norms.jsonl',global_errors)
    save_json(out/'summary.json',{'created_utc':now(),'record_id':rid,'arm':'random_energy_619','k':1024,
        'generated_sequence_reproduced':True,'positions':len(global_errors),
        'max_layer_relative_error':max(r['relative_error'] for r in observations),
        'max_combined_layer_relative_error':max(r['relative_error'] for r in global_errors),
        'layers_positions_above_2_percent':sum(r['relative_error']>.02 for r in observations),
        'largest_relative_errors':sorted(observations,key=lambda r:r['relative_error'],reverse=True)[:10],
        'code_sha256':digest(__file__),
        'scope':'One previously failed control, selected for numerical diagnosis; not an estimate for all controls.'})
    del state,cache,engine,model
    cleanup()
    print('Precision audit complete')


if __name__=='__main__':main()
