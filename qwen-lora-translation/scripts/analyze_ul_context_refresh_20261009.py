"""Score the complete new outputs; freeze a dev-only shortlist before regression."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
import argparse
import json
import numpy as np
from ul_context_refresh_support_20261009 import *
from diagnose_replay_data_20260927 import findings
from critical_spans_v2_20260928 import review_flags

def analyze(split):
    check_frozen();cfg=read(PROTOCOL);REPORT.mkdir(exist_ok=True)
    assert not (REPORT/f'{split}.summary.json').exists()
    if split=='regression300':assert read(REPORT/'dev-selection.json')['status']=='FROZEN_BEFORE_NEW_REGRESSION_OUTPUTS'
    rows=read(OLD_REPORT/f'{split}.comparison.json')
    oldsummary=read(OLD_REPORT/'summary.json')['splits'][split]
    renames={'sft':'batch2_sft','dpo':'batch2_dpo'}
    texts={renames.get(k,k):[r['translations'][k] for r in rows] for k in rows[0]['translations']}
    cs={renames.get(k,k):[r['COMET'][k] for r in rows] for k in rows[0]['COMET']}
    from transformers import AutoTokenizer
    tokenizer=AutoTokenizer.from_pretrained('/home/researcher/Models/metrics/xlm-roberta-large-tokenizer',local_files_only=True)
    capacities={};samples={};stops={};new=[]
    for arm in cfg['generated_arms']:
        for step in [cfg['steps']]:
            key='ul_context_refresh61_dpo';new.append(key);path=generation_path(arm,step,split)
            complete=read(path.with_suffix('.complete.json'));assert complete['status']=='PASS';verify(complete['files'])
            raw=read_jsonl(path);assert len(raw)==len(rows)
            assert [(r['segment_id'],r['group_id']) for r in raw]==[(r['segment_id'],r['group_id']) for r in rows]
            texts[key]=[r['raw_text'].strip() for r in raw];stops[key]=[r['stop_reason'] for r in raw]
            samples[key]=[{'src':r['source'],'ref':r['reference'],'mt':t} for r,t in zip(rows,texts[key])]
            lens=[{k:len(tokenizer.encode(v,add_special_tokens=True)) for k,v in sample.items()} for sample in samples[key]]
            capacities[key]={'lengths':lens,'overflow':[{'segment_id':rows[i]['segment_id'],'lengths':v} for i,v in enumerate(lens) if max(v.values())>510]}
    save(REPORT/f'{split}.capacity.json',{'effective_limit':510,'systems':capacities,'policy':'retain complete text; withhold whole-system COMET on any overflow; never truncate or subset-average'},exclusive=True)
    assert not any(v['overflow'] for v in capacities.values()), 'New full text exceeds COMET capacity; preserve all text and repair a versioned scorer before continuing.'
    from grpo_reward_worker import Scorer
    scorer=Scorer('mps');assert scorer.input_limit==510
    probe_rows=read(OLD_REPORT/'dev200.comparison.json')[:2]
    probe=scorer.scores([{'src':r['source'],'ref':r['reference'],'mt':r['translations']['G_parent']} for r in probe_rows])
    delta=max(abs(s-r['COMET']['G_parent']) for s,r in zip(probe,probe_rows));assert delta<1e-5
    save(REPORT/f'{split}.scorer-parity.json',{'status':'PASS','max_absolute_difference':delta},exclusive=True)
    scored=0
    for key in new:
        if capacities[key]['overflow']:scores=[None]*len(rows)
        else:
            scores=[]
            for start in range(0,len(rows),20):
                scores+=scorer.scores(samples[key][start:start+20])
                print(json.dumps({'phase':'COMET','split':split,'endpoint':key,'done':len(scores),'total':len(rows)}),flush=True)
            scored+=len(scores)
        cs[key]=scores
        save(REPORT/f'{split}__{key}.scores.json',[{'segment_id':r['segment_id'],'COMET':s} for r,s in zip(rows,scores)],exclusive=True)
    del scorer
    from analyze_sft_ablation import paired_metrics
    valid={k:np.array(v) for k,v in cs.items() if all(x is not None for x in v)}
    aggregate,boot,signatures,groups,_=paired_metrics(texts,valid,rows)
    for k in texts:aggregate['COMET'].setdefault(k,None)
    ds=[f'DS_{i:02}' for i in range(1,11)];draw=np.random.default_rng(20260927).integers(0,10,(2000,10));comparisons={}
    pairlist=[]
    for arm in cfg['generated_arms']:
        key='ul_context_refresh61_dpo'
        pairlist.extend([(key,'G_parent'),(key,'SFT_S'),(key,'old_random_replay'),(key,'old_targeted_replay'),(key,'old27_sft'),(key,'old27_dpo'),(key,'old27_anchored'),(key,'batch1_sft'),(key,'batch1_dpo'),(key,'batch2_sft'),(key,'batch2_dpo'),(key,'expanded58_dpo'),(key,'deployment53_dpo'),(key,'deployment53_sft'),(key,'refreshed53_dpo'),(key,'deployment61_dpo'),(key,'priority61_dpo'),(key,'span_anchor61_dpo'),(key,'error_token_ul61_dpo')])
    # Primary contrast: refreshed-context UL minus frozen original-context UL v9; previous local-CE and priority controls are cached.
    for metric,values in aggregate.items():
        comparisons[metric]={'DeepSeek10_mean':float(np.mean([values[d] for d in ds])),'pairs':{}}
        dboot=np.stack([boot[metric][d] for d in ds]);dsboot=dboot[draw,np.arange(2000)[:,None]].mean(axis=1)
        for a,b in pairlist:
            good=values[a] is not None and values[b] is not None
            comparisons[metric]['pairs'][a+'_minus_'+b]={'delta':values[a]-values[b] if good else None,
                'ci95':np.quantile(boot[metric][a]-boot[metric][b],[.025,.975]).tolist() if good else None}
        for a in new+['old_random_replay','old_targeted_replay']:
            good=values[a] is not None
            comparisons[metric]['pairs'][a+'_minus_DeepSeek10']={'delta':values[a]-comparisons[metric]['DeepSeek10_mean'] if good else None,
                'ci95':np.quantile(boot[metric][a]-dsboot,[.025,.975]).tolist() if good else None}
    diagnostics={renames.get(k,k):v for k,v in oldsummary['diagnostics'].items()}
    for key in new:
        flags=[findings(r['source'],t) for r,t in zip(rows,texts[key])]
        diagnostics[key]={'rows':len(rows),'caps':sum(s!='eos' for s in stops[key]),'empty':sum(not s for s in texts[key]),
            'large_dynamic_repetition':sum(f['large_dynamic_repetition'] for f in flags),
            'syntax_review_candidates':sum(bool(f['syntax_review_flags']) for f in flags),
            'format_is_review_flag_not_error_rate':True,'COMET_status':'FULL_POPULATION' if key in valid else 'WITHHELD_WHOLE_SYSTEM'}
    for key in new+['G_parent','SFT_S','batch1_sft','batch1_dpo','batch2_sft','batch2_dpo']:
        literal=[review_flags(r['source'],t) for r,t in zip(rows,texts[key])]
        diagnostics[key]['literal_review_candidates']=sum(bool(f['missing_literals'] or f['added_literals']) for f in literal)
        diagnostics[key]['literal_review_kind_counts']={kind:sum(any(v['kind']==kind for v in f['missing_literals']+f['added_literals']) for f in literal) for kind in ['bracket','reference','icon','number']}
    combined=[{'segment_id':r['segment_id'],'group_id':r['group_id'],'source':r['source'],'reference':r['reference'],'module':r['module'],
        'translations':{k:v[i] for k,v in texts.items()},'COMET':{k:v[i] for k,v in cs.items()},
        'checks':{k:findings(r['source'],v[i]) for k,v in texts.items()},'literal_checks':{k:review_flags(r['source'],texts[k][i]) for k in new+['G_parent','SFT_S','batch1_sft','batch1_dpo','batch2_sft','batch2_dpo']},'human_preference':'','human_notes':''} for i,r in enumerate(rows)]
    save(REPORT/f'{split}.comparison.json',combined,exclusive=True)
    summary={'scope':cfg['scope'],'records':len(rows),'groups':groups,'metrics':aggregate,'comparisons':comparisons,
        'diagnostics':diagnostics,'signatures':signatures,'actual_new_COMET_scores':scored,'new_endpoints':new,'new_API_calls':0,'challenge_opened':False}
    quality_not_lower=aggregate['COMET']['ul_context_refresh61_dpo'] is not None and aggregate['COMET']['error_token_ul61_dpo'] is not None and aggregate['COMET']['ul_context_refresh61_dpo']>=aggregate['COMET']['error_token_ul61_dpo'] and aggregate['BLEU']['ul_context_refresh61_dpo']>=aggregate['BLEU']['error_token_ul61_dpo']
    intervals_positive=all(comparisons[m]['pairs']['ul_context_refresh61_dpo_minus_error_token_ul61_dpo']['ci95'] is not None and comparisons[m]['pairs']['ul_context_refresh61_dpo_minus_error_token_ul61_dpo']['ci95'][0]>0 for m in ['COMET','BLEU'])
    summary['preference_contrast']={'COMET_and_BLEU_points_not_lower':quality_not_lower,'both_metric_ci95_lower_above_zero':intervals_positive,
        'qualitative_semantic_review':'PENDING','interpretation':'Same DPO61 and88order, exactly two separate auxiliary UL contexts refreshed from genuine v9 greedy; four masks and alpha0.1 retained, +4 actual UL input token passes. Full texts and lengths differ; not pure-prefix causality. No human-gold, independent-test or multi-seed claim.'}
    save(REPORT/f'{split}.summary.json',summary,exclusive=True)
    np.savez_compressed(REPORT/f'{split}.bootstrap.npz',**{f'{m}__{k}':v for m,systems in boot.items() for k,v in systems.items()})
    if split=='dev200':
        candidates=new;eligibility={}
        for key in candidates:
            d=diagnostics[key]
            gates={'full_COMET':key in valid,'no_caps':d['caps']==0,'no_empty':d['empty']==0,'no_large_dynamic_repetition':d['large_dynamic_repetition']==0,
                'COMET_point_not_below_parent':aggregate['COMET'][key] is not None and aggregate['COMET'][key]>=aggregate['COMET']['G_parent'],
                'BLEU_point_not_below_parent':aggregate['BLEU'][key]>=aggregate['BLEU']['G_parent'],
                'raw_syntax_review_count_not_above_parent':d['syntax_review_candidates']<=diagnostics['G_parent']['syntax_review_candidates']}
            eligibility[key]={'gates':gates,'eligible':all(gates.values())}
        eligible=[k for k,v in eligibility.items() if v['eligible']]
        ordered=sorted(eligible,key=lambda k:(-aggregate['COMET'][k],-aggregate['BLEU'][k],k))
        save(REPORT/'dev-selection.json',{'status':'FROZEN_BEFORE_NEW_REGRESSION_OUTPUTS','utc':utc(),'protocol':item(PROTOCOL),
            'eligibility':eligibility,'provisional_candidate':ordered[0] if ordered else None,'eligible_order':ordered,
            'decision':'PROVISIONAL_REVIEW_CANDIDATE' if ordered else 'NO_ENDPOINT_PASSES_DEV_GATE',
            'interpretation':'point-value exploration, not statistical noninferiority or human quality certification',
            'regression_policy':'evaluate fixed new endpoint, do not reselect using regression scores'},exclusive=True)
    files=[p for p in REPORT.iterdir() if p.is_file() and (p.name.startswith(split) or (split=='dev200' and p.name=='dev-selection.json'))]
    save(REPORT/f'{split}.analysis-manifest.json',{'utc':utc(),'status':'COMPUTED_AWAITING_INDEPENDENT_AUDIT','files':[item(f) for f in sorted(files)]},exclusive=True)
    print(json.dumps({'phase':'analysis_complete','split':split,'new_COMET':scored}),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--split',required=True,choices=['dev200','regression300']);analyze(p.parse_args().split)
