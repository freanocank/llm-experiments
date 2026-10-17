#!/usr/bin/env python3
"""Full cached-comparator evaluation of the fixed Seed44 semantic endpoint."""
import argparse
import gc
import json
import os
import traceback

os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',MLX_ENABLE_TF32='1')
from seed44_semantic_support_20261014 import *


def old_rows(split):
    return read(ROOT/'reports/deployment-round2-v2-20261008'/f'{split}.comparison.json')


def prompts_for(split, tok):
    from sft_support import serialize_data
    if split=='dev200':
        valid=serialize_data(PACKAGE,tok,'valid')
        return [{'segment_id':r['segment_id'],'group_id':r['group_id'],'tokens':r['tokens'][:r['prefix']]} for r in valid]
    return read_jsonl(ROOT/read(PROTOCOL)['regression_prompts'])


def load_model_at(cfg, adapter):
    import mlx.core as mx
    from mlx_vlm.utils import load_model
    from mlx_vlm.trainer.utils import apply_lora_layers
    mx.set_memory_limit(16*1024**3);mx.set_cache_limit(1024**3);mx.random.seed(42)
    m=apply_lora_layers(load_model(Path(cfg['base_model']),lazy=False,strict=True,trust_remote_code=False),str(adapter))
    m.eval()
    return m


def generate(split):
    check_frozen();cfg=read(PROTOCOL)
    run=ROOT/cfg['generation_run']
    for d in ('inputs','outputs','logs'):(run/d).mkdir(parents=True,exist_ok=True)
    train=ROOT/cfg['arms']['dpo']['run']
    manifest=read(train/'run-manifest.json');assert manifest['status']=='complete';verify(manifest['files'])
    assert read(QUEUE/'training-audit.json')['status']=='PASS'
    if split=='regression300':
        assert read(REPORT/'dev-selection.json')['status']=='FROZEN_BEFORE_REGRESSION_GENERATION'
    import mlx.core as mx
    from transformers import AutoTokenizer
    from generate_deployment_errors_20261008 import generate_preserving_failure
    tok=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
    pp=prompts_for(split,tok);rr=old_rows(split)
    assert [(r['segment_id'],r['group_id']) for r in rr]==[(r['segment_id'],r['group_id']) for r in pp]
    assert len(pp)==(200 if split=='dev200' else 300)
    adapter=endpoint_path();model=load_model_at(cfg,adapter)
    path=generation_path('dpo',cfg['steps'],split);assert not path.exists()
    save(run/'inputs'/f'{split}.prompts.json',pp,exclusive=True)
    save(run/'inputs'/f'{split}.generation.json',{'utc':utc(),'protocol':item(PROTOCOL),'adapter':item(adapter/'adapters.safetensors'),
        'prompt_file':item(run/'inputs'/f'{split}.prompts.json'),'count':len(pp),'max_tokens':512,'MLX_ENABLE_TF32':'1'},exclusive=True)
    for i,p in enumerate(pp,1):
        out=generate_preserving_failure(mx,model,tok,p['tokens'])
        append(path,{'index':i,'segment_id':p['segment_id'],'group_id':p['group_id'],**out})
        if out['failure_traceback']:raise RuntimeError('Full partial output retained; generation stopped')
        if i%50==0:event(run,'generation',split=split,done=i,total=len(pp))
    save(path.with_suffix('.complete.json'),{'status':'PASS','rows':len(pp),'files':[item(path),item(run/'inputs'/f'{split}.prompts.json'),item(run/'inputs'/f'{split}.generation.json')],'utc':utc()},exclusive=True)
    check_frozen()


def analyze(split):
    import numpy as np
    from analyze_sft_ablation import paired_metrics
    from diagnose_replay_data_20260927 import findings
    from grpo_reward_worker import Scorer
    check_frozen();cfg=read(PROTOCOL);key=cfg['result_key'];rows=old_rows(split)
    path=generation_path('dpo',cfg['steps'],split);verify(read(path.with_suffix('.complete.json'))['files'])
    output=read_jsonl(path);assert len(output)==len(rows)
    assert [r['segment_id'] for r in rows]==[r['segment_id'] for r in output]
    texts={c:[r['translations'][c] for r in rows] for c in ['SFT_S','G_parent','deployment61_dpo']+[f'DS_{i:02}' for i in range(1,11)]}
    cs={c:[r['COMET'][c] for r in rows] for c in texts}
    parent=read(ROOT/cfg['parent_dev_cache' if split=='dev200' else 'parent_regression_cache'])
    assert [(r['segment_id'],r['group_id'],r['source'],r['reference']) for r in rows]==[(r['segment_id'],r['group_id'],r['source'],r['reference']) for r in parent]
    texts['Seed44_parent']=[r['G'] if split=='dev200' else r['translations']['G_seed44'] for r in parent]
    cs['Seed44_parent']=[r['G_COMET'] if split=='dev200' else r['COMET']['G_seed44'] for r in parent]
    texts[key]=[r['raw_text'].strip() for r in output]
    samples=[{'src':r['source'],'ref':r['reference'],'mt':t} for r,t in zip(rows,texts[key])]
    scorer=Scorer('mps')
    lengths=[scorer.lengths(s) for s in samples]
    overflow=[{'segment_id':r['segment_id'],'sample':s,'lengths':n} for r,s,n in zip(rows,samples,lengths) if max(n.values())>scorer.input_limit]
    save(REPORT/f'{split}.capacity.json',{'limit':scorer.input_limit,'lengths':lengths,'overflow':overflow,'full_rows':len(rows)},exclusive=True)
    assert not overflow,'New COMET capacity failure: full inputs retained, no truncation or omitted scores'
    original=scorer.scores([{'src':r['source'],'ref':r['reference'],'mt':t} for r,t in zip(rows[:4],texts['Seed44_parent'][:4])])
    assert max(abs(a-b) for a,b in zip(original,cs['Seed44_parent'][:4]))<=1e-5
    values=[]
    for i in range(0,len(rows),20):
        values+=scorer.scores(samples[i:i+20])
        print(json.dumps({'phase':'COMET','split':split,'done':len(values),'total':len(rows)}),flush=True)
    cs[key]=values
    save(REPORT/f'{split}.new-scores.json',[{'segment_id':r['segment_id'],'COMET':v,'lengths':n} for r,v,n in zip(rows,values,lengths)],exclusive=True)
    del scorer;gc.collect()
    complete={c:np.array(v) for c,v in cs.items() if all(x is not None for x in v)}
    agg,boot,signatures,groups,_=paired_metrics(texts,complete,rows)
    for c in texts:agg['COMET'].setdefault(c,None)
    ds=[f'DS_{i:02}' for i in range(1,11)]
    draw=np.random.default_rng(20260927).integers(0,10,(2000,10));contrasts={}
    for metric in agg:
        values=agg[metric];contrasts[metric]={}
        for c in ['Seed44_parent','deployment61_dpo','SFT_S','G_parent']:
            good=values[key] is not None and values[c] is not None
            contrasts[metric][c]={'delta':values[key]-values[c] if good else None,
                'ci95':np.quantile(boot[metric][key]-boot[metric][c],[.025,.975]).tolist() if good else None}
        dm=float(np.mean([values[d] for d in ds]));matrix=np.stack([boot[metric][d] for d in ds])
        dsboot=matrix[draw,np.arange(2000)[:,None]].mean(axis=1)
        contrasts[metric]['DeepSeek10']={'mean':dm,'delta':values[key]-dm,
            'ci95':np.quantile(boot[metric][key]-dsboot,[.025,.975]).tolist()}
    checks={c:[findings(r['source'],t) for r,t in zip(rows,tt)] for c,tt in texts.items()}
    diagnostics={c:{'empty':sum(not t for t in tt),'large_dynamic_repetition':sum(r['large_dynamic_repetition'] for r in checks[c]),
        'syntax_review_candidates':sum(bool(r['syntax_review_flags']) for r in checks[c])} for c,tt in texts.items()}
    diagnostics[key]['caps']=sum(r['stop_reason']!='eos' for r in output)
    combined=[{'segment_id':r['segment_id'],'group_id':r['group_id'],'source':r['source'],'reference':r['reference'],'module':r['module'],
        'translations':{c:v[i] for c,v in texts.items()},'COMET':{c:v[i] for c,v in cs.items()},
        'checks':{c:v[i] for c,v in checks.items()},'human_preference':'','human_notes':''} for i,r in enumerate(rows)]
    save(REPORT/f'{split}.comparison.json',combined,exclusive=True)
    summary={'utc':utc(),'scope':cfg['scope'],'records':len(rows),'groups':groups,'metrics':agg,'contrasts':contrasts,
        'diagnostics':diagnostics,'metric_signatures':signatures,'new_COMET_scores':len(output),
        'new_outputs':len(output),'independent_confirmation':False,'human_semantic_review':'PENDING','no_API_calls':True,
        'challenge_body_read_in_this_attempt':False,'challenge_previously_exposed':True}
    save(REPORT/f'{split}.summary.json',summary,exclusive=True)
    np.savez_compressed(REPORT/f'{split}.bootstrap.npz',**{f'{m}__{c}':v for m,cc in boot.items() for c,v in cc.items()})
    if split=='dev200':
        d=diagnostics[key]
        gates={m+'_point_not_below_Seed44':agg[m][key]>=agg[m]['Seed44_parent'] for m in ['COMET','BLEU','chrF']}
        gates.update(full_COMET=True,no_caps=d['caps']==0,no_empty=d['empty']==0,no_large_dynamic_repetition=d['large_dynamic_repetition']==0,
            syntax_candidates_not_above_Seed44=d['syntax_review_candidates']<=diagnostics['Seed44_parent']['syntax_review_candidates'])
        save(REPORT/'dev-selection.json',{'utc':utc(),'status':'FROZEN_BEFORE_REGRESSION_GENERATION','gates':gates,
            'decision':'PROVISIONAL_SEMANTIC_REVIEW_CANDIDATE' if all(gates.values()) else 'NO_ENDPOINT_PASSES_DEV_GATE',
            'fixed_endpoint':44,'regression_reselection':False,'statistical_or_human_quality_certification':False},exclusive=True)
    print(json.dumps({'phase':'complete','split':split,'new_metrics':{m:v[key] for m,v in agg.items()},'contrasts':contrasts},ensure_ascii=False),flush=True)
    check_frozen()


def diagnose():
    check_frozen();cfg=read(PROTOCOL);plan=read(QUEUE/'diagnostic-plan.json')
    selected={r['segment_id']:r for r in read(PACKAGE/'preference-pairs.json')}
    import mlx.core as mx
    from transformers import AutoTokenizer
    from generate_deployment_errors_20261008 import generate_preserving_failure
    tok=AutoTokenizer.from_pretrained(cfg['base_model'],local_files_only=True,trust_remote_code=False)
    path=REPORT/'training-side-diagnostic.jsonl';assert not path.exists()
    save(REPORT/'training-side-diagnostic.inputs.json',[selected[i] for i in plan['training_IDs']],exclusive=True)
    for system,adapter in [('Seed44_parent',ROOT/cfg['initializer']),(cfg['result_key'],endpoint_path())]:
        m=load_model_at(cfg,adapter)
        for identifier in plan['training_IDs']:
            p=selected[identifier];r=generate_preserving_failure(mx,m,tok,p['chosen_tokens'][:p['prefix']])
            append(path,{'system':system,'segment_id':identifier,'source':p['source'],'reference':p['project_target'],**r})
            if r['failure_traceback']:raise RuntimeError('Full diagnostic output retained')
        del m;gc.collect();mx.clear_cache()
    save(REPORT/'training-side-diagnostic.complete.json',{'status':'PASS','rows':24,'files':[item(path),item(REPORT/'training-side-diagnostic.inputs.json')],
        'scope':'Training-side full greedy outputs; semantic reading still pending, not unseen accuracy.'},exclusive=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('op',choices=['generate','analyze','diagnose']);p.add_argument('--split',choices=['dev200','regression300']);a=p.parse_args()
    if a.op=='diagnose':diagnose()
    else:
        assert a.split
        {'generate':generate,'analyze':analyze}[a.op](a.split)
