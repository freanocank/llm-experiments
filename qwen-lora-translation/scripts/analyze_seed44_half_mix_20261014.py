import argparse, gc, json, os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
from seed44_half_mix_20261014 import ROOT, QUEUE, REPORT, PROTOCOL, read, save, verify, item, read_jsonl, check_frozen, generation_path, utc

def old_rows(split):
    return read(ROOT/'reports/seed44-semantic-20261014'/f'{split}.comparison.json')

def analyze(split):
    import numpy as np
    from analyze_sft_ablation import paired_metrics
    from diagnose_replay_data_20260927 import findings
    from grpo_reward_worker import Scorer
    check_frozen();cfg=read(PROTOCOL);key=cfg['result_key'];rows=old_rows(split)
    path=generation_path('dpo',cfg['steps'],split);verify(read(path.with_suffix('.complete.json'))['files'])
    output=read_jsonl(path);assert len(output)==len(rows)
    assert [r['segment_id'] for r in rows]==[r['segment_id'] for r in output]
    texts={c:[r['translations'][c] for r in rows] for c in ['SFT_S','G_parent','deployment61_dpo','seed44_semantic61_dpo']+[f'DS_{i:02}' for i in range(1,11)]}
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
        for c in ['Seed44_parent','seed44_semantic61_dpo','deployment61_dpo','SFT_S','G_parent']:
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
            'fixed_coefficient':0.5,'new_optimizer_updates':0,'regression_reselection':False,'statistical_or_human_quality_certification':False},exclusive=True)
    print(json.dumps({'phase':'complete','split':split,'new_metrics':{m:v[key] for m,v in agg.items()},'contrasts':contrasts},ensure_ascii=False),flush=True)
    check_frozen()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--split',choices=['dev200','regression300'],required=True);analyze(p.parse_args().split)
