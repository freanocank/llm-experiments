"""One finite, training-only local generation batch after explicit source review."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='1')
import gc
import json
import sys
import traceback
from pathlib import Path
from string import Template
from independent_replay_support_20261004 import ROOT, check_frozen, item, read, read_jsonl, save, append, utc, verify
from mine_training_errors_20261004 import OUT, POOL, BASE, ADAPTER


def main():
    check_frozen();plan=read(OUT/'plan.json');verify(plan['inputs'])
    review=read(OUT/'source-review.json');assert review['status']=='ALL32_FULL_SOURCE_TARGET_READ_NOT_HUMAN_GOLD'
    assert item(OUT/'source-candidates.json')['sha256']==review['candidate_file_sha256']
    candidates=read(OUT/'source-candidates.json')
    decisions={r['segment_id']:r for r in review['rows']}
    chosen=[p for p in candidates if decisions[p['row']['segment_id']]['decision']=='KEEP_FOR_GENERATION']
    assert len(chosen)==review['retained_for_generation']==17
    assert all(decisions[p['row']['segment_id']]['full_source_and_project_target_actually_read'] for p in candidates)
    manifest=OUT/'generation-manifest.json';assert not manifest.exists()
    import mlx.core as mx
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    from transformers import AutoTokenizer
    from run_valid_comparison import generate
    tok=AutoTokenizer.from_pretrained(str(BASE),local_files_only=True,trust_remote_code=False)
    prompt=read(POOL/'prompt.json');prompts=[]
    for p in chosen:
        row=p['row'];user=Template(prompt['user_template']).substitute(module=row['module'],context=row['context'],source=row['source'])
        messages=[{'role':'system','content':prompt['system']},{'role':'user','content':user}]
        tokens=tok.apply_chat_template(messages,tokenize=True,return_dict=False,add_generation_prompt=True,**prompt['chat_template_kwargs'])
        full=tok.apply_chat_template(messages+[{'role':'assistant','content':row['target']}],tokenize=True,return_dict=False,add_generation_prompt=False,**prompt['chat_template_kwargs'])
        assert full[:len(tokens)]==tokens and row['tokens']=={'prefix':len(tokens),'complete':len(full),'supervised':len(full)-len(tokens),'prefix_matches':True}
        assert len(full)<=1024
        prompts.append({'review_index':p['review_index'],'segment_id':row['segment_id'],'group_id':row['leakage_group_id'],'messages':messages,'tokens':tokens,'source':row['source'],'project_target':row['target']})
    with (OUT/'generation-prompts.jsonl').open('x') as stream:
        for row in prompts:stream.write(json.dumps(row,ensure_ascii=False)+'\n')
    files=plan['inputs']+[item(p) for p in [OUT/'plan.json',OUT/'source-candidates.json',OUT/'source-review.json',OUT/'generation-prompts.jsonl',Path(__file__),ROOT/'scripts/mine_training_errors_20261004.py',ROOT/'scripts/run_valid_comparison.py']]
    save(OUT/'generation-freeze.json',{'utc':utc(),'files':files,'rows':len(prompts)},exclusive=True)
    save(manifest,{'utc':utc(),'status':'running','pid':os.getpid(),'rows':17,'generator':str(ADAPTER.relative_to(ROOT)),'purpose':'Training-only candidate negatives, not evaluation or preference labels','training_updates':0,'new_API_calls':0,'challenge_body_read':False},exclusive=True)
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    model=apply_lora_layers(load_model(BASE,lazy=False,strict=True,trust_remote_code=False),str(ADAPTER));model.eval()
    counts={'eos':0,'caps':0,'empty':0};out=OUT/'generated-candidates.jsonl';assert not out.exists()
    for index,p in enumerate(prompts,1):
        result=generate(model,tok,p['tokens'],512)
        counts['eos']+=result['stop_reason']=='eos';counts['caps']+=result['stop_reason']!='eos';counts['empty']+=not result['raw_text'].strip()
        append(out,{'index':index,'review_index':p['review_index'],'segment_id':p['segment_id'],'group_id':p['group_id'],'generator':str(ADAPTER.relative_to(ROOT)),**result})
        event={'utc':utc(),'phase':'generation','done':index,'total':17,'seconds':result['seconds'],'output_tokens':result['output_tokens'],'stop':result['stop_reason'],'peak_metal_gb':mx.get_peak_memory()/1e9}
        append(OUT/'generation-events.jsonl',event);print(json.dumps(event),flush=True)
        gc.collect();mx.clear_cache()
    del model;gc.collect();mx.clear_cache();verify(files);check_frozen()
    assert len(read_jsonl(out))==17
    save(OUT/'generation-complete.json',{'utc':utc(),'status':'ALL17_RAW_OUTPUTS_RETAINED_PREFERENCE_REVIEW_PENDING','rows':17,'counts':counts,'files':[item(out),item(OUT/'generation-prompts.jsonl'),item(OUT/'generation-freeze.json')],'peak_metal_gb':mx.get_peak_memory()/1e9,'optimizer_updates':0,'COMET_calls':0,'automatic_monitoring':False},exclusive=True)
    state=read(manifest);state.update(status='complete',pid=None,completed_utc=utc(),counts=counts);save(manifest,state)
    print('COMPLETE_TRAINING_ONLY_GENERATION_NO_LABELS_OR_UPDATES',flush=True)


if __name__=='__main__':
    try:main()
    except BaseException:
        OUT.mkdir(parents=True,exist_ok=True)
        with (OUT/'generation-failure.txt').open('x') as f:f.write(traceback.format_exc())
        p=OUT/'generation-manifest.json'
        if p.exists():
            s=read(p);s.update(status='failed',pid=None,failed_utc=utc());save(p,s)
        raise
