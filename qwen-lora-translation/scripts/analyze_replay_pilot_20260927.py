"""Full-population scoring and paired exploratory replay comparison."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
import math
import numpy as np
from replay_pilot_support_20260927 import *
from diagnose_replay_data_20260927 import findings

def main():
    check_frozen();config=read(PROTOCOL)
    assert not REPORT.exists(),'Do not overwrite an analysis attempt'
    REPORT.mkdir()
    olddev=read(ROOT/'reports/strong-sft-grpo-low-lr-20260924/comparison.local.json')
    oldtest=read(ROOT/'reports/independent-test300-20260927/comparison.local.json')
    populations={'dev200':olddev,'regression300':oldtest}
    all_data={};new_samples={};capacities={}
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained('/home/researcher/Models/metrics/xlm-roberta-large-tokenizer',local_files_only=True)
    for split,rows in populations.items():
        texts={};comet={};stops={}
        for arm,spec in config['arms'].items():
            run=ROOT/spec['run'];manifest=read(run/'run-manifest.json')
            assert manifest['status']=='complete';verify(manifest['files'])
            generated=read_jsonl(run/f'outputs/{split}.jsonl')
            assert len(generated)==len(rows)
            assert [(r['segment_id'],r['group_id']) for r in rows]==[(r['segment_id'],r['group_id']) for r in generated]
            texts[arm]=[r['raw_text'].strip() for r in generated];stops[arm]=[r['stop_reason'] for r in generated]
            samples=[{'src':r['source'],'ref':r['reference'],'mt':t} for r,t in zip(rows,texts[arm])]
            lens=[{k:len(tok.encode(v,add_special_tokens=True)) for k,v in x.items()} for x in samples]
            key=f'{split}__{arm}';new_samples[key]=samples
            capacities[key]={'lengths':lens,'overflow':[{'segment_id':rows[i]['segment_id'],'lengths':n} for i,n in enumerate(lens) if max(n.values())>510]}
        if split=='dev200':
            texts.update(SFT_S=[r['S'] for r in rows],G_parent=[r['G'] for r in rows])
            comet.update(SFT_S=[r['S_COMET'] for r in rows],G_parent=[r['G_COMET'] for r in rows])
            stops.update(SFT_S=['cached_complete']*len(rows),G_parent=['cached_complete']*len(rows))
            for n in range(1,11):
                saved=read(ROOT/f'reports/deepseek-repeat-scores-20260923/round-{n:02}-scores.local.json')
                assert [(r['segment_id'],r['source'],r['reference']) for r in saved]==[(r['segment_id'],r['source'],r['reference']) for r in rows]
                key=f'DS_{n:02}';texts[key]=[r['new_deepseek'] for r in saved];comet[key]=[r['new_COMET'] for r in saved]
        else:
            for key,old in [('SFT_S','SFT_S'),('G_parent','G_seed42')]+[(f'DS_{n:02}',f'DS_{n:02}') for n in range(1,11)]:
                texts[key]=[r['translations'][old] for r in rows];comet[key]=[r['COMET'][old] for r in rows]
                saved=read_jsonl(ROOT/f'runs/2026-09-27_independent_test300_01/outputs/{old}.jsonl')
                stops[key]=[r['stop_reason'] for r in saved]
        all_data[split]={'rows':rows,'texts':texts,'COMET':comet,'stops':stops}
    save(REPORT/'capacity.json',{'utc':utc(),'effective_limit':510,'systems':capacities,
        'policy':'whole-system COMET withheld on any overflow; all texts kept and full BLEU/chrF reported'},exclusive=True)
    from grpo_reward_worker import Scorer
    scorer=Scorer('mps');assert scorer.input_limit==510
    probe=scorer.scores([{'src':r['source'],'ref':r['reference'],'mt':r['G']} for r in olddev[:2]])
    assert max(abs(v-r['G_COMET']) for v,r in zip(probe,olddev[:2]))<1e-5
    save(REPORT/'comet-regression-check.json',{'status':'PASS','max_abs_difference':max(abs(v-r['G_COMET']) for v,r in zip(probe,olddev[:2]))})
    actual=0
    for key,samples in new_samples.items():
        split,arm=key.split('__');rows=all_data[split]['rows']
        if capacities[key]['overflow']:scores=[None]*len(samples)
        else:
            scores=[]
            for start in range(0,len(samples),20):
                scores+=scorer.scores(samples[start:start+20])
                print(json.dumps({'phase':'score','system':key,'done':len(scores),'total':len(samples)}),flush=True)
            actual+=len(scores)
        all_data[split]['COMET'][arm]=scores
        save(REPORT/f'{key}.scores.json',[{'segment_id':r['segment_id'],'COMET':s} for r,s in zip(rows,scores)],exclusive=True)
    del scorer
    from analyze_sft_ablation import paired_metrics
    summary={'scope':'POST_TEST_EXPLORATORY_REPLAY_NOT_NEW_INDEPENDENT_CONFIRMATION','splits':{},'actual_new_COMET_scores':actual,
             'human_review':'NOT_RUN','challenge_opened':False,'new_API_calls':0,'selected_steps':{a:256 for a in config['arms']}}
    boot_save={}
    for split,data in all_data.items():
        rows,texts,cs=data['rows'],data['texts'],data['COMET']
        valid={k:np.array(v) for k,v in cs.items() if all(x is not None for x in v)}
        aggregate,boot,signatures,groups,_=paired_metrics(texts,valid,rows)
        for key in texts:aggregate['COMET'].setdefault(key,None)
        comparisons={};ds=[f'DS_{i:02}' for i in range(1,11)]
        draw=np.random.default_rng(20260927).integers(0,10,(2000,10))
        for metric,values in aggregate.items():
            comps={}
            for a,b in [('targeted','random_matched'),('targeted','G_parent'),('random_matched','G_parent'),('targeted','SFT_S')]:
                good=values[a] is not None and values[b] is not None
                comps[f'{a}_minus_{b}']={'delta':values[a]-values[b] if good else None,
                    'ci95':np.quantile(boot[metric][a]-boot[metric][b],[.025,.975]).tolist() if good else None}
            dmean=float(np.mean([values[d] for d in ds]));db=np.stack([boot[metric][d] for d in ds]);dr=db[draw,np.arange(2000)[:,None]].mean(axis=1)
            for a in config['arms']:
                good=values[a] is not None
                comps[f'{a}_minus_DeepSeek10']={'delta':values[a]-dmean if good else None,
                    'ci95':np.quantile(boot[metric][a]-dr,[.025,.975]).tolist() if good else None}
            comparisons[metric]={'DeepSeek10_mean':dmean,'pairs':comps}
            boot_save.update({f'{split}__{metric}__{k}':v for k,v in boot[metric].items()})
        diagnostics={}
        for arm,values in texts.items():
            flags=[findings(r['source'],v) for r,v in zip(rows,values)]
            diagnostics[arm]={'rows':len(rows),'syntax_review_candidates':sum(bool(f['syntax_review_flags']) for f in flags),
                'large_dynamic_repetition':sum(f['large_dynamic_repetition'] for f in flags),
                'empty':sum(not v for v in values),
                'caps':sum(s in ['max_tokens','length'] for s in data['stops'].get(arm,[])) if arm in data['stops'] and all(s!='cached_complete' for s in data['stops'][arm]) else None,
                'COMET_status':'FULL_POPULATION' if arm in valid else 'WITHHELD_WHOLE_SYSTEM',
                'format_is_review_flag_not_error_rate':True}
        summary['splits'][split]={'records':len(rows),'groups':groups,'metrics':aggregate,'comparisons':comparisons,'diagnostics':diagnostics,'signatures':signatures}
        combined=[{'segment_id':r['segment_id'],'group_id':r['group_id'],'source':r['source'],'reference':r['reference'],'module':r['module'],
                   'translations':{a:v[i] for a,v in texts.items()},'COMET':{a:v[i] for a,v in cs.items()},
                   'checks':{a:findings(r['source'],v[i]) for a,v in texts.items()},'human_preference':'','human_notes':''} for i,r in enumerate(rows)]
        save(REPORT/f'{split}.comparison.json',combined,exclusive=True)
    save(REPORT/'summary.json',summary,exclusive=True)
    np.savez_compressed(REPORT/'bootstrap.npz',**boot_save)
    save(REPORT/'analysis-manifest.json',{'utc':utc(),'status':'COMPUTED_AWAITING_INDEPENDENT_AUDIT',
        'files':[item(f) for f in sorted(REPORT.iterdir()) if f.is_file()]},exclusive=True)
    print(json.dumps({'phase':'analysis_complete','new_COMET_scores':actual}),flush=True)

if __name__=='__main__':main()
