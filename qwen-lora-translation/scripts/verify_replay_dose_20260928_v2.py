"""Independent full-output and public-metric readback; no model scoring or writes to old artifacts."""
import json
import math
import numpy as np
from sacrebleu.metrics import BLEU,CHRF
from replay_dose_support_20260928_v2 import *

def main():
    check_frozen();cfg=read(PROTOCOL);checks=[];outcount=0;summaries={}
    for arm,spec in cfg['arms'].items():
        run=ROOT/spec['reconstruction_run'];m=read(run/'run-manifest.json');assert m['status']=='complete';verify(m['files'])
        a=read(run/'outputs/trajectory-audit.json');assert a['status']=='PASS' and a['loss_and_gradient_steps_exact']==128
        steps=read_jsonl(run/'logs/train_steps.jsonl');old=read_jsonl(ROOT/spec['original_run']/'logs/train_steps.jsonl')[:128]
        assert len(steps)==128 and [s['step'] for s in steps]==list(range(1,129))
        for x,y in zip(steps,old):
            for k in ['step','segment_id','loss','gradient_norm_before_clip','supervised_tokens','complete_tokens','learning_rate']:assert x[k]==y[k]
        for n in [64,128]:assert sum(r['supervised_tokens'] for r in steps[:n])==spec['prefixes'][str(n)]['supervised_tokens']
        for cp in read(run/'outputs/result.json')['checkpoints']:verify(cp['files'])
        assert read(run/'outputs/reload-check.json')['status']=='PASS'
    cases=[]
    for split,n in [('dev200',200),('regression300',300)]:
        verify(read(REPORT/f'{split}.analysis-manifest.json')['files'])
        info=read(REPORT/f'{split}.summary.json');summaries[split]=info
        rows=read(REPORT/f'{split}.comparison.json');old=read(OLD_REPORT/f'{split}.comparison.json')
        assert len(rows)==len(old)==info['records']==n and len({r['segment_id'] for r in rows})==n
        for r,o in zip(rows,old):
            assert all(r[k]==o[k] for k in ['segment_id','group_id','source','reference','module'])
            for key in o['translations']:
                nk=key+'_256' if key in cfg['arms'] else key
                assert r['translations'][nk]==o['translations'][key] and r['COMET'][nk]==o['COMET'][key]
        capacity=read(REPORT/f'{split}.capacity.json')['systems']
        for arm in cfg['arms']:
            for step in [64,128]:
                key=f'{arm}_{step:03}';raw=read_jsonl(generation_path(arm,step,split));scores=read(REPORT/f'{split}__{key}.scores.json')
                assert len(raw)==len(scores)==n
                for x,s,r in zip(raw,scores,rows):
                    assert x['segment_id']==s['segment_id']==r['segment_id'] and x['group_id']==r['group_id']
                    assert x['raw_text'].strip()==r['translations'][key] and s['COMET']==r['COMET'][key]
                    assert x['output_tokens']==len(x['generated_token_ids']) and x['stop_reason'] in ['eos','max_tokens','length']
                    assert (s['COMET'] is None)==bool(capacity[key]['overflow'])
                    assert s['COMET'] is None or math.isfinite(s['COMET'])
                assert sum(x['stop_reason']!='eos' for x in raw)==info['diagnostics'][key]['caps'];outcount+=n
        boot=np.load(REPORT/f'{split}.bootstrap.npz');refs=[r['reference'] for r in rows]
        groups=sorted({r['group_id'] for r in rows});indices=[[i for i,r in enumerate(rows) if r['group_id']==g] for g in groups]
        draws=np.random.default_rng(42).integers(0,len(groups),(2000,len(groups)))
        for key in rows[0]['translations']:
            texts=[r['translations'][key] for r in rows];cs=[r['COMET'][key] for r in rows]
            for metric,scorer in [('BLEU',BLEU(tokenize='zh',smooth_method='exp',effective_order=False)),('chrF',CHRF(char_order=6,word_order=0,beta=2))]:
                public=scorer.corpus_score(texts,[refs]).score;assert abs(public-info['metrics'][metric][key])<1e-10
                for b in [1,511,1555]:
                    ids=[i for gi in draws[b] for i in indices[gi]]
                    v=scorer.corpus_score([texts[i] for i in ids],[[refs[i] for i in ids]]).score
                    assert abs(v-boot[f'{metric}__{key}'][b])<1e-10
            if all(s is not None for s in cs):assert abs(sum(cs)/n-info['metrics']['COMET'][key])<1e-10
            else:assert all(s is None for s in cs) and info['metrics']['COMET'][key] is None
        selected=['G_parent','random_matched_064','random_matched_128','random_matched_256','targeted_064','targeted_128','targeted_256']
        for r in rows:
            if any(r['checks'][k]['syntax_review_flags'] or r['checks'][k]['large_dynamic_repetition'] for k in selected):
                cases.append({'split':split,**r,'review_status':'MODEL_CONTEXT_REVIEW_PENDING','human_review':'NOT_RUN'})
        checks.append({'split':split,'records':n,'systems':len(rows[0]['translations']),'all_full_corpus_metrics_recomputed':True})
    assert outcount==2000
    decision=read(REPORT/'dev-selection.json')
    from datetime import datetime
    boundary=datetime.fromisoformat(decision['utc'])
    for arm in cfg['arms']:
        for step in [64,128]:assert generation_path(arm,step,'regression300').stat().st_mtime>=boundary.timestamp()
    save(REPORT/'summary.json',{'scope':'POST_TEST_EXPLORATORY_DOSE_COMPARISON','splits':summaries,'dev_selection':decision,
        'actual_new_COMET_scores':sum(x['actual_new_COMET_scores'] for x in summaries.values()),'full_new_outputs':outcount,
        'human_review':'NOT_RUN','challenge_opened':False,'new_API_calls':0},exclusive=True)
    save(REPORT/'structural-review-cases.json',cases,exclusive=True)
    save(REPORT/'independent-audit.json',{'status':'PASS','utc':utc(),'new_raw_to_score_to_comparison_outputs':outcount,'checks':checks,
        'exact_reconstruction_steps_per_arm':128,'all_cached_results_unchanged':True,'public_bootstrap_spotcheck_draws':[1,511,1555],
        'dev_selection_before_new_regression_outputs':True,'new_API_calls':0,'challenge_opened':False,'summary':item(REPORT/'summary.json')},exclusive=True)
    print(json.dumps({'status':'PASS','new_outputs':outcount,'new_COMET_scores':sum(x['actual_new_COMET_scores'] for x in summaries.values())}),flush=True)

if __name__=='__main__':main()
