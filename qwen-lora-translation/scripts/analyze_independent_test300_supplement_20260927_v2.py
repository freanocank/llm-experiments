"""Preserve the failed COMET primary endpoint; score only complete systems as secondary evidence."""
import os
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
import argparse
import csv
import math
import traceback
from collections import Counter
import numpy as np
from independent_test_support_20260927 import *
from corpus_rules import syntax_flags
from analyze_independent_test300_20260927 import load_all,ci,csv_safe

def score():
    verify(read(RUN/'inputs/supplement-freeze.json')['files'])
    verify(read(RUN/'inputs/supplement-fix-freeze.json')['files'])
    population,outputs=load_all()
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained('/home/researcher/Models/metrics/xlm-roberta-large-tokenizer',local_files_only=True)
    samples={c:[{'src':r['source'],'ref':r['reference'],'mt':o['raw_text'].strip()} for r,o in zip(population,rs)] for c,rs in outputs.items()}
    lengths={c:[{k:len(tok.encode(v,add_special_tokens=True)) for k,v in s.items()} for s in ss] for c,ss in samples.items()}
    bad={c:[{'segment_id':population[i]['segment_id'],'lengths':n} for i,n in enumerate(ns) if max(n.values())>510] for c,ns in lengths.items()}
    bad={c:v for c,v in bad.items() if v}
    assert bad,'Supplement is only for preserved full-text capacity failure'
    assert not (REPORT/'summary.json').exists(),'Do not replace a completed result'
    save(REPORT/'supplementary-capacity-v2.json',{'utc':utc(),'lengths':lengths,'overflow':bad,
        'primary_COMET':'BLOCKED','policy':'No full-system COMET for any system with even one overflow. All 300 outputs retained. Other systems scored on all 300. Full BLEU/chrF for all systems.'},exclusive=True)
    from grpo_reward_worker import Scorer
    scorer=Scorer('mps');assert scorer.input_limit==510
    old=read(ROOT/'reports/strong-sft-grpo-low-lr-20260924/comparison.local.json')[:2]
    probe=scorer.scores([{'src':r['source'],'ref':r['reference'],'mt':r['G']} for r in old])
    gate={'utc':utc(),'actual':probe,'expected':[r['G_COMET'] for r in old],
        'max_abs_difference':max(abs(v-r['G_COMET']) for v,r in zip(probe,old)),'tolerance':1e-5}
    save(REPORT/f'comet-regression-supplement.{os.getpid()}.json',gate,exclusive=True)
    assert gate['max_abs_difference']<=1e-5
    scored=0
    for cell,ss in samples.items():
        path=REPORT/f'{cell}.scores.jsonl';complete=REPORT/f'{cell}.scores.complete.json'
        if complete.exists():
            verify(read(complete)['files']);scored+=read(complete)['actual_scores'];continue
        assert not path.exists()
        if cell in bad:
            values=[None]*300
            status='WHOLE_SYSTEM_COMET_WITHHELD_FULL_TEXT_OVERFLOW'
        else:
            values=[];status='FULL_300_COMET'
            for offset in range(0,300,20):
                values+=scorer.scores(ss[offset:offset+20])
                event('supplementary_scoring_progress',cell=cell,done=len(values),total=300)
            assert len(values)==300 and all(math.isfinite(x) for x in values)
            scored+=300
        with path.open('x') as stream:
            for row,value,ns in zip(population,values,lengths[cell]):
                stream.write(json.dumps({'segment_id':row['segment_id'],'cell':cell,'COMET':value,
                    'score_status':status,'token_lengths':ns},allow_nan=False)+'\n')
        save(complete,{'utc':utc(),'status':status,'records':300,'actual_scores':0 if cell in bad else 300,
            'files':[item(path)],'translation_sha256':sha(RUN/f'outputs/{cell}.jsonl'),
            'full_output_retained':True,'overflow':bad.get(cell,[])},exclusive=True)
        event('supplementary_scoring_system_complete',cell=cell,status=status,actual_scores=0 if cell in bad else 300)
    save(REPORT/'scoring-complete.json',{'status':'SUPPLEMENTARY_COMPLETE_PRIMARY_COMET_BLOCKED','utc':utc(),
        'actual_scores':scored,'withheld_systems':list(bad),'score_records':4200,'raw_outputs_retained':4200,
        'files':[item(REPORT/f'{c}.scores.jsonl') for c in cells()],'truncated_for_scoring':0,
        'partial_system_COMET_means':0},exclusive=True)

def analyze():
    verify(read(RUN/'inputs/supplement-freeze.json')['files'])
    verify(read(RUN/'inputs/supplement-fix-freeze.json')['files'])
    population,outputs=load_all();score_status=read(REPORT/'scoring-complete.json');verify(score_status['files'])
    scores={c:rows(REPORT/f'{c}.scores.jsonl') for c in cells()}
    for c,rs in scores.items():
        assert len(rs)==300 and [r['segment_id'] for r in rs]==[r['segment_id'] for r in population]
    texts={c:[r['raw_text'].strip() for r in out] for c,out in outputs.items()}
    comet={c:np.array([r['COMET'] for r in rs]) for c,rs in scores.items() if all(r['COMET'] is not None for r in rs)}
    from analyze_sft_ablation import paired_metrics
    aggregate,boot,signatures,groups,_=paired_metrics(texts,comet,population)
    for c in cells():aggregate['COMET'].setdefault(c,None)
    gs=['G_seed42','G_seed43','G_seed44'];ds=[f'DS_{i:02}' for i in range(1,11)]
    draw=np.random.default_rng(20260927).integers(0,10,(2000,10));comparisons={};spread={}
    for m,values in aggregate.items():
        def stats(names):
            if any(values[c] is None for c in names):return {'mean':None,'sample_std':None,'min':None,'max':None,'n_complete_systems':sum(values[c] is not None for c in names),'required_systems':len(names)}
            v=[values[c] for c in names]
            return {'mean':float(np.mean(v)),'sample_std':float(np.std(v,ddof=1)),'min':min(v),'max':max(v),'n_complete_systems':len(v),'required_systems':len(v)}
        spread[m]={'GRPO':stats(gs),'DeepSeek':stats(ds)}
        gm=spread[m]['GRPO']['mean'];dm=spread[m]['DeepSeek']['mean']
        db=np.stack([boot[m][c] for c in ds]) if dm is not None else None
        dr=db[draw,np.arange(2000)[:,None]].mean(axis=1) if db is not None else None
        gb=np.mean([boot[m][c] for c in gs],axis=0) if gm is not None else None
        comp={'GRPO_mean':gm,'DeepSeek_mean':dm,'delta':gm-dm if gm is not None and dm is not None else None,
            'paired_group_plus_repeat_ci95':ci(gb-dr) if gb is not None and dr is not None else None,
            'paired_group_conditional_ci95':ci(gb-db.mean(axis=0)) if gb is not None and db is not None else None,
            'each_GRPO_vs_DeepSeek_mean':{},'each_GRPO_vs_same_SFT':{}}
        for c in gs:
            good=values[c] is not None and dm is not None
            comp['each_GRPO_vs_DeepSeek_mean'][c]={'delta':values[c]-dm if good else None,
                'descriptive_ci95':ci(boot[m][c]-dr) if good else None}
            good=values[c] is not None and values['SFT_S'] is not None
            comp['each_GRPO_vs_same_SFT'][c]={'delta':values[c]-values['SFT_S'] if good else None,
                'descriptive_ci95':ci(boot[m][c]-boot[m]['SFT_S']) if good else None}
        comparisons[m]=comp
    diagnostics={}
    for c in cells():
        flags=[syntax_flags(r['source'],t) for r,t in zip(population,texts[c])]
        diagnostics[c]={'records':300,'format_review_candidates':sum(bool(f) for f in flags),
            'format_flags':dict(Counter(f for ff in flags for f in ff)),
            'caps':sum(r['stop_reason'] in ('max_tokens','length') for r in outputs[c]),'empty':sum(not t for t in texts[c]),
            'COMET_P10':float(np.quantile(comet[c],.1)) if c in comet else None,
            'COMET_below_0_7':int(np.sum(comet[c]<.7)) if c in comet else None,
            'COMET_status':'FULL_300' if c in comet else 'WITHHELD_ENTIRE_SYSTEM_DUE_TO_OVERFLOW',
            'label':'format candidates are not human error rates'}
    winners=[c for c in gs if all(aggregate[m][c] is not None and comparisons[m]['DeepSeek_mean'] is not None and aggregate[m][c]>comparisons[m]['DeepSeek_mean'] for m in ('COMET','BLEU'))]
    summary={'status':'SUPPLEMENTARY_COMPUTED_PRIMARY_COMET_BLOCKED_AUDIT_PENDING','utc':utc(),
        'records':300,'groups':groups,'systems':cells(),'metrics':aggregate,'comparisons':comparisons,
        'spread':spread,'signatures':signatures,'point_winners_both_primary_metrics':winners,
        'stable_numeric_lead_rule_met':False,'primary_intervals_both_positive':False,
        'primary_endpoint_status':'NOT_COMPUTABLE_FULL_TEXT_OVERFLOW','no_primary_metric_substitution':True,
        'withheld_systems':score_status['withheld_systems'],'actual_COMET_scores':score_status['actual_scores'],
        'diagnostics':diagnostics,'human_review':'NOT_RUN','challenge':'NOT_OPENED','test_reselection':False,
        'api_run':read(RUN/'outputs/api-complete.json')}
    combined=[{**r,'translations':{c:texts[c][i] for c in cells()},'COMET':{c:scores[c][i]['COMET'] for c in cells()},
        'format_review_flags':{c:syntax_flags(r['source'],texts[c][i]) for c in cells()},
        'human_preference':'','human_evaluation':''} for i,r in enumerate(population)]
    save(REPORT/'summary.json',summary,exclusive=True);save(REPORT/'comparison.local.json',combined,exclusive=True)
    assignments=read(RUN/'inputs/blind-review-assignment.json')['assignments'];byid={r['segment_id']:r for r in combined}
    with (REPORT/'blind-review-60.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['segment_id','原文','项目参考','译文A','译文B','译文C','译文D','译文E','偏好','人工评价'])
        for a in assignments:
            r=byid[a['segment_id']];w.writerow([csv_safe(x) for x in [r['segment_id'],r['source'],r['reference'],*[r['translations'][a['candidate_to_cell'][c]] for c in 'ABCDE'],'','']])
    with (REPORT/'all-systems-summary.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['系统','COMET','BLEU','chrF','COMET状态','长度截止','格式待审条数'])
        for c in cells():w.writerow([c,*[aggregate[m][c] for m in ('COMET','BLEU','chrF')],diagnostics[c]['COMET_status'],diagnostics[c]['caps'],diagnostics[c]['format_review_candidates']])
    def display(v):return '—' if v is None else f'{v:.6f}'
    lines=['# 独立300条测试','',
        '**原定COMET主比较无法完整计算，不能据此宣称稳定超过DeepSeek。** 超容量系统保留全部300条输出，整组COMET均值不报。没有丢掉坏样本计算平均分，没有截断或替换译文。','',
        '| 系统 | COMET | BLEU | chrF |','|---|---:|---:|---:|']
    for c in ['SFT_S',*gs]:lines.append('| '+c+' | '+' | '.join(display(aggregate[m][c]) for m in ('COMET','BLEU','chrF'))+' |')
    for label,k in [('三GRPO均值','GRPO_mean'),('DeepSeek十轮均值','DeepSeek_mean')]:lines.append('| '+label+' | '+' | '.join(display(comparisons[m][k]) for m in ('COMET','BLEU','chrF'))+' |')
    lines+=['','BLEU/chrF包含全部300条，包括达到生成长度上限的重复输出。COMET仅对所有300条均能完整评分的系统报告组均值。没有把仅两种子的COMET平均数冒充三种子路线结果。','',
        '所有固定种子、全部DeepSeek十轮均保留。23个文本组配对重采样及API轮次重采样2000次，不能把4200条输出当成4200条独立原文。',
        '格式规则仅生成待审候选。60条匿名评价事先抽样，人工评价尚未完成；challenge100未使用。测试结果不用于更换模型、改提示、重选节点或训练到过线。']
    (REPORT/'README_ZH.md').write_text('\n'.join(lines)+'\n')
    np.savez_compressed(REPORT/'bootstrap.npz',**{m+'__'+c:v for m,arms in boot.items() for c,v in arms.items()},repeat_draws=draw)
    save(REPORT/'analysis-manifest.json',{'utc':utc(),'status':'SUPPLEMENTARY_WITH_PRIMARY_FAILURE_RETAINED',
        'files':[item(x) for x in sorted(REPORT.iterdir()) if x.is_file() and x.name!='analysis-manifest.json']},exclusive=True)
    event('supplementary_analysis_complete',withheld=score_status['withheld_systems'],primary='NOT_COMPUTABLE')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['score','analyze']);args=parser.parse_args()
    try:globals()[args.phase]()
    except BaseException:
        (RUN/f'logs/supplement-{args.phase}.failure.{os.getpid()}.txt').write_text(traceback.format_exc());raise
