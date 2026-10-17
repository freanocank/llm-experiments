"""Finite actual model alternatives; never fabricate or edit a negative."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='1')
import gc
import json
import time
import traceback
from pathlib import Path
from string import Template
from independent_replay_support_20261004 import ROOT, check_frozen, read, read_jsonl, item, save, append, utc, verify
from mine_training_errors_20261004 import BASE, ADAPTER, POOL, OUT as FIRST
from mine_training_errors_round2_20261004 import OUT as SECOND

OUT=ROOT/'reports/training-error-sampling-20261004'


def sample(model,tok,prefix,mx):
    cache=model.language_model.make_cache();x=mx.array([prefix],dtype=mx.int32)
    output=[];stop=None;start=time.monotonic()
    for _ in range(512):
        logits=model.language_model(x,cache=cache).logits[0,-1].astype(mx.float32)
        token=int(mx.random.categorical(logits/0.7).item())
        if token in (248044,248046):stop=token;break
        output.append(token);x=mx.array([[token]],dtype=mx.int32)
    return {'raw_text':tok.decode(output,skip_special_tokens=False),'generated_token_ids':output,'output_tokens':len(output),'stop_reason':'eos' if stop else 'max_tokens','stop_token_id':stop,'seconds':time.monotonic()-start}


def main():
    check_frozen();verify(read(FIRST/'generation-freeze.json')['files']);assert not OUT.exists()
    sources=[];inputs=[]
    for batch in [FIRST,SECOND]:
        plan=read(batch/'plan.json');verify(plan['inputs']);review=read(batch/'source-review.json')
        inputs.extend([item(batch/'plan.json'),item(batch/'source-candidates.json'),item(batch/'source-review.json')])
        decisions={r['segment_id']:r['decision'] for r in review['rows']}
        for p in read(batch/'source-candidates.json'):
            if decisions[p['row']['segment_id']]=='KEEP_FOR_GENERATION':sources.append({'batch':str(batch.relative_to(ROOT)),**p})
    assert len(sources)==len({p['row']['segment_id'] for p in sources})==26
    inputs.extend([item(BASE/'model.safetensors'),item(ADAPTER/'adapters.safetensors'),item(ADAPTER/'adapter_config.json'),item(POOL/'prompt.json'),item(Path(__file__))])
    OUT.mkdir()
    save(OUT/'plan.json',{'utc':utc(),'status':'REGISTERED_BEFORE_GPU_OR_OUTPUTS','hypothesis':'Greedy17 diagnostics are mostly correct. A bounded set of actual stochastic outputs on26 separately source-reviewed real originals may reveal concrete conditional/actor/omission errors without changing originals or fabrication.',
        'unique_sources':26,'candidates_per_source':3,'outputs':78,'adapter':str(ADAPTER.relative_to(ROOT)),'sampler':{'temperature':0.7,'top_p':1,'top_k':None,'repetition_penalty':1,'seed':42,'max_new_tokens':512,'eos':[248044,248046],'order':'first batch source-review order then second batch order; three serial fresh-cache samples per source'},
        'negative_selection':'Retain all78 full outputs/tokens. Read each; choose at most one original negative per source only for visible concrete material errors. Deterministic first accepted sample index, no scoring or target rewriting. Similarity/style alone are not preferences.',
        'same_original_thresholds':'Adequate unchanged original, concrete source-supported candidate error, EOS/nonempty, full training capacity. Maintain combined8-new/3-long/3-role-or-condition minimum.',
        'evaluation':'Any later200 evaluation remains the frozen native greedy prompt/decoding; diagnostic sampling does not change evaluation settings.',
        'inputs':inputs,'generation_only':True,'formal_next_training':'NOT_REGISTERED_OR_STARTED','challenge_body_read':False,'automatic_monitoring':False,'new_API_calls':0,'human_gold':False},exclusive=True)
    import mlx.core as mx
    from transformers import AutoTokenizer
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    tok=AutoTokenizer.from_pretrained(str(BASE),local_files_only=True,trust_remote_code=False);prompt=read(POOL/'prompt.json');prompts=[]
    for p in sources:
        r=p['row'];messages=[{'role':'system','content':prompt['system']},{'role':'user','content':Template(prompt['user_template']).substitute(module=r['module'],context=r['context'],source=r['source'])}]
        tokens=tok.apply_chat_template(messages,tokenize=True,return_dict=False,add_generation_prompt=True,**prompt['chat_template_kwargs'])
        full=tok.apply_chat_template(messages+[{'role':'assistant','content':r['target']}],tokenize=True,return_dict=False,add_generation_prompt=False,**prompt['chat_template_kwargs'])
        assert r['tokens']=={'prefix':len(tokens),'complete':len(full),'supervised':len(full)-len(tokens),'prefix_matches':True} and full[:len(tokens)]==tokens and len(full)<=1024
        prompts.append({**p,'messages':messages,'tokens':tokens})
    save(OUT/'prompts.json',prompts,exclusive=True);frozen=inputs+[item(OUT/'plan.json'),item(OUT/'prompts.json')];save(OUT/'freeze.json',{'utc':utc(),'files':frozen},exclusive=True)
    save(OUT/'manifest.json',{'utc':utc(),'status':'running','pid':os.getpid(),'sources':26,'outputs':78,'optimizer_updates':0},exclusive=True)
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    model=apply_lora_layers(load_model(BASE,lazy=False,strict=True,trust_remote_code=False),str(ADAPTER));model.eval();counts={'eos':0,'caps':0,'empty':0}
    index=0;output=OUT/'sampled-candidates.jsonl'
    for p in prompts:
        for sample_index in range(1,4):
            index+=1;result=sample(model,tok,p['tokens'],mx);counts['eos']+=result['stop_reason']=='eos';counts['caps']+=result['stop_reason']!='eos';counts['empty']+=not result['raw_text'].strip()
            append(output,{'index':index,'batch':p['batch'],'source_review_index':p['review_index'],'sample_index':sample_index,'segment_id':p['row']['segment_id'],'group_id':p['row']['leakage_group_id'],**result})
            event={'utc':utc(),'done':index,'total':78,'sample_index':sample_index,'output_tokens':result['output_tokens'],'stop_reason':result['stop_reason'],'peak_metal_gb':mx.get_peak_memory()/1e9};append(OUT/'events.jsonl',event);print(json.dumps(event),flush=True)
            gc.collect();mx.clear_cache()
    del model;gc.collect();mx.clear_cache();verify(frozen);check_frozen();assert len(read_jsonl(output))==78
    save(OUT/'complete.json',{'utc':utc(),'status':'ALL78_FULL_OUTPUTS_RETAINED_REVIEW_PENDING','rows':78,'counts':counts,'files':[item(output),item(OUT/'freeze.json')],'peak_metal_gb':mx.get_peak_memory()/1e9,'optimizer_updates':0},exclusive=True)
    state=read(OUT/'manifest.json');state.update(status='complete',pid=None,completed_utc=utc(),counts=counts);save(OUT/'manifest.json',state);print('SAMPLING_COMPLETE_REVIEW_PENDING',flush=True)


if __name__=='__main__':
    try:main()
    except BaseException:
        OUT.mkdir(parents=True,exist_ok=True)
        with (OUT/'failure.txt').open('x') as f:f.write(traceback.format_exc())
        p=OUT/'manifest.json'
        if p.exists():
            state=read(p);state.update(status='failed',pid=None,failed_utc=utc());save(p,state)
        raise
