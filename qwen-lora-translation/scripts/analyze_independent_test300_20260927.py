"""Complete-text scoring and preregistered independent-test analysis."""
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

def load_all():
    check_frozen()
    verify(read(RUN/'inputs/analysis-freeze.json')['files'])
    prompts=rows(RUN/'inputs/prompts.jsonl');population=rows(RUN/'inputs/scoring_rows.jsonl')
    assert [(r['segment_id'],r['source']) for r in population]==[(r['segment_id'],r['source']) for r in prompts]
    outputs={c:check_outputs(c,prompts) for c in cells()}
    for c in cells():verify(read(RUN/f'outputs/{c}.complete.json')['files'])
    return population,outputs

def score():
    population,outputs=load_all()
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained('/home/researcher/Models/metrics/xlm-roberta-large-tokenizer',local_files_only=True)
    batches={c:[{'src':r['source'],'ref':r['reference'],'mt':o['raw_text'].strip()} for r,o in zip(population,values)] for c,values in outputs.items()}
    lengths={c:[{k:len(tok.encode(v,add_special_tokens=True)) for k,v in sample.items()} for sample in samples] for c,samples in batches.items()}
    overflow=[{'cell':c,'segment_id':population[i]['segment_id'],'lengths':n} for c,ns in lengths.items() for i,n in enumerate(ns) if max(n.values())>512]
    capacity={'utc':utc(),'status':'PASS' if not overflow else 'STOP_FULL_TEXT_OVER_CAPACITY',
        'records_per_system':300,'systems':14,'triples':4200,'lengths':lengths,'overflow':overflow,'excluded':0,'truncated':0}
    capacity_path=REPORT/'full-text-capacity.json'
    if not capacity_path.exists():save(capacity_path,capacity,exclusive=True)
    assert not overflow,'At least one full text cannot be scored; stop all-system COMET comparison without exclusions'
    from grpo_reward_worker import Scorer
    scorer=Scorer('mps')
    assert scorer.input_limit==512
    # Check neural scoring against historical values without looking for favorable test scores.
    historical=read(ROOT/'reports/strong-sft-grpo-low-lr-20260924/comparison.local.json')[:2]
    probe=scorer.scores([{'src':r['source'],'ref':r['reference'],'mt':r['G']} for r in historical])
    gate={'utc':utc(),'actual':probe,'expected':[r['G_COMET'] for r in historical],
        'max_abs_difference':max(abs(v-r['G_COMET']) for v,r in zip(probe,historical)),'tolerance':1e-5}
    save(REPORT/f'comet-regression.{os.getpid()}.json',gate,exclusive=True)
    assert gate['max_abs_difference']<=gate['tolerance'],'Historical scorer reproduction failed'
    for cell,samples in batches.items():
        path=REPORT/f'{cell}.scores.jsonl'
        complete=REPORT/f'{cell}.scores.complete.json'
        if complete.exists():
            verify(read(complete)['files']);continue
        assert not path.exists(),'Incomplete score file requires explicit recovery, never silent overwrite'
        values=[]
        for offset in range(0,300,20):
            values+=scorer.scores(samples[offset:offset+20])
            event('scoring_progress',cell=cell,done=len(values),total=300)
        assert len(values)==300 and all(math.isfinite(v) for v in values)
        with path.open('x') as stream:
            for row,value,ns in zip(population,values,lengths[cell]):
                stream.write(json.dumps({'segment_id':row['segment_id'],'cell':cell,'COMET':value,'token_lengths':ns})+'\n')
        save(complete,{'status':'PASS','utc':utc(),'records':300,'files':[item(path)],
            'translation_sha256':sha(RUN/f'outputs/{cell}.jsonl'),'full_text':True,'excluded':0},exclusive=True)
        event('scoring_system_complete',cell=cell,COMET=float(np.mean(values)))
    check_frozen()
    save(REPORT/'scoring-complete.json',{'status':'PASS','utc':utc(),'scores':4200,'systems':14,
        'files':[item(REPORT/f'{c}.scores.jsonl') for c in cells()],'truncated':0,'excluded':0},exclusive=True)

def ci(values):
    return [float(x) for x in np.quantile(values,[.025,.975])]

def csv_safe(value):
    text=str(value)
    return "'"+text if text.startswith(('=','+','-','@')) else text

def analyze():
    population,outputs=load_all()
    verify(read(REPORT/'scoring-complete.json')['files'])
    scores={c:rows(REPORT/f'{c}.scores.jsonl') for c in cells()}
    for c,rs in scores.items():
        assert len(rs)==300 and [r['segment_id'] for r in rs]==[r['segment_id'] for r in population]
        assert all(r['cell']==c and math.isfinite(r['COMET']) for r in rs)
    texts={c:[r['raw_text'].strip() for r in values] for c,values in outputs.items()}
    comet={c:np.array([r['COMET'] for r in values]) for c,values in scores.items()}
    from analyze_sft_ablation import paired_metrics
    aggregate,bootstrap,signatures,groups,_=paired_metrics(texts,comet,population)
    gs=['G_seed42','G_seed43','G_seed44'];ds=[f'DS_{i:02}' for i in range(1,11)]
    repeat_draws=np.random.default_rng(20260927).integers(0,10,size=(2000,10))
    comparisons={};spread={}
    for metric,values in aggregate.items():
        gb=np.mean([bootstrap[metric][c] for c in gs],axis=0)
        db=np.stack([bootstrap[metric][c] for c in ds])
        # Same source-group draw across all systems; API repetitions resampled as full rounds.
        db_repeated=db[repeat_draws,np.arange(2000)[:,None]].mean(axis=1)
        gmean=float(np.mean([values[c] for c in gs]));dmean=float(np.mean([values[c] for c in ds]))
        comparisons[metric]={'GRPO_mean':gmean,'DeepSeek_mean':dmean,'delta':gmean-dmean,
            'paired_group_plus_repeat_ci95':ci(gb-db_repeated),
            'paired_group_conditional_ci95':ci(gb-db.mean(axis=0)),
            'each_GRPO_vs_DeepSeek_mean':{c:{'delta':values[c]-dmean,
                'descriptive_ci95':ci(bootstrap[metric][c]-db_repeated)} for c in gs},
            'each_GRPO_vs_same_SFT':{c:{'delta':values[c]-values['SFT_S'],
                'descriptive_ci95':ci(bootstrap[metric][c]-bootstrap[metric]['SFT_S'])} for c in gs}}
        spread[metric]={label:{'mean':float(np.mean(v)),'sample_std':float(np.std(v,ddof=1)),
            'min':min(v),'max':max(v),'n_systems_or_repeats':len(v)} for label,v in
            [('GRPO',[values[c] for c in gs]),('DeepSeek',[values[c] for c in ds])]}
    point_winners=[c for c in gs if all(aggregate[m][c]>comparisons[m]['DeepSeek_mean'] for m in ('COMET','BLEU'))]
    intervals_positive=all(comparisons[m]['paired_group_plus_repeat_ci95'][0]>0 for m in ('COMET','BLEU'))
    diagnostics={}
    for cell in cells():
        flags=[syntax_flags(r['source'],text) for r,text in zip(population,texts[cell])]
        diagnostics[cell]={'records':300,'format_review_candidates':sum(bool(f) for f in flags),
            'format_flags':dict(Counter(f for fs in flags for f in fs)),
            'caps':sum(r['stop_reason'] in ('max_tokens','length') for r in outputs[cell]),
            'empty':sum(not t for t in texts[cell]),'COMET_P10':float(np.quantile(comet[cell],.1)),
            'COMET_below_0_7':int(np.sum(comet[cell]<.7)),
            'label':'diagnostic flags and distribution only; not human error or pass rates'}
    summary={'status':'COMPUTATION_COMPLETE_PENDING_INDEPENDENT_AUDIT_AND_HUMAN_REVIEW','utc':utc(),
        'population':'independent held-out test300','records':300,'groups':groups,'systems':cells(),
        'metrics':aggregate,'comparisons':comparisons,'spread':spread,'signatures':signatures,
        'point_winners_both_primary_metrics':point_winners,
        'stable_numeric_lead_rule_met':len(point_winners)==3 and intervals_positive,
        'all_three_required':True,'primary_intervals_both_positive':intervals_positive,
        'diagnostics':diagnostics,'human_review':'NOT_RUN','challenge':'NOT_OPENED',
        'test_reselection':False,'future_seed_generalization':'not established by three fixed branches',
        'api_run':read(RUN/'outputs/api-complete.json')}
    combined=[]
    for i,row in enumerate(population):
        combined.append({**row,'translations':{c:texts[c][i] for c in cells()},
            'COMET':{c:float(comet[c][i]) for c in cells()},
            'format_review_flags':{c:syntax_flags(row['source'],texts[c][i]) for c in cells()},
            'human_preference':'','human_evaluation':''})
    save(REPORT/'summary.json',summary,exclusive=True)
    save(REPORT/'comparison.local.json',combined,exclusive=True)
    assignments=read(RUN/'inputs/blind-review-assignment.json')['assignments'];byid={r['segment_id']:r for r in combined}
    with (REPORT/'blind-review-60.csv').open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['segment_id','原文','项目参考','译文A','译文B','译文C','译文D','译文E','偏好','人工评价'])
        for assignment in assignments:
            row=byid[assignment['segment_id']]
            writer.writerow([csv_safe(x) for x in [row['segment_id'],row['source'],row['reference'],
                *[row['translations'][assignment['candidate_to_cell'][x]] for x in 'ABCDE'],'','']])
    with (REPORT/'all-systems-summary.csv').open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['系统','COMET','BLEU','chrF','格式待审条数','长度截止','空输出'])
        for c in cells():writer.writerow([c,*[aggregate[m][c] for m in ('COMET','BLEU','chrF')],diagnostics[c]['format_review_candidates'],diagnostics[c]['caps'],diagnostics[c]['empty']])
    lines=['# 独立300条测试：完整结果','',
        '四个本地模型已在读取测试结果前冻结。DeepSeek同300条重复10次；全部14组、4200个原始输出保留。测试不用于挑选种子或调整训练。','',
        '| 系统 | COMET | BLEU | chrF |','|---|---:|---:|---:|']
    for c in ['SFT_S',*gs]:lines.append('| '+c+' | '+' | '.join(f'{aggregate[m][c]:.6f}' for m in ('COMET','BLEU','chrF'))+' |')
    for label,key in [('三GRPO均值','GRPO_mean'),('DeepSeek十轮均值','DeepSeek_mean')]:
        lines.append('| '+label+' | '+' | '.join(f'{comparisons[m][key]:.6f}' for m in ('COMET','BLEU','chrF'))+' |')
    lines+=['',f'预先登记的双主指标稳定数值领先规则：{"满足" if summary["stable_numeric_lead_rule_met"] else "未满足"}。三个固定GRPO中同时超过DeepSeek均值：{len(point_winners)}/3。','',
        '| 三GRPO均值−DeepSeek十轮均值 | 差值 | 配对文本组及API轮次95%区间 |','|---|---:|---|']
    for m,v in comparisons.items():lines.append(f'| {m} | {v["delta"]:+.6f} | [{v["paired_group_plus_repeat_ci95"][0]:+.6f}, {v["paired_group_plus_repeat_ci95"][1]:+.6f}] |')
    lines+=['','同一300条不能当成4200条独立样本。三个GRPO共用一个SFT起点；区间条件于这三个固定分支，不能保证未来所有训练种子。COMET不是准确率，BLEU/chrF不是人工质量分。',
        '格式规则仅生成待审候选；60条盲评表已按源文分层预选，人工评价未完成。所有原文、参考和译文完整保留。',
        '容量审计不允许截断或剔除任何一条；若输出长度截止，保留并单列。独立CPU审计、图表和Excel留档另行提供。',
        '本轮结束后保留正负结果；不反复使用该测试集训练到过线。challenge100未打开。']
    (REPORT/'README_ZH.md').write_text('\n'.join(lines)+'\n')
    np.savez_compressed(REPORT/'bootstrap.npz',**{m+'__'+c:v for m,arms in bootstrap.items() for c,v in arms.items()},repeat_draws=repeat_draws)
    save(REPORT/'analysis-manifest.json',{'utc':utc(),'status':'CALCULATED',
        'protocol_sha256':sha(PROTOCOL),'files':[item(x) for x in sorted(REPORT.iterdir()) if x.is_file() and x.name!='analysis-manifest.json']},exclusive=True)
    event('analysis_complete',point_winners=point_winners,stable_numeric_lead=summary['stable_numeric_lead_rule_met'])

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['score','analyze']);args=parser.parse_args()
    try:globals()[args.phase]()
    except BaseException:
        (RUN/f'logs/{args.phase}.failure.{os.getpid()}.txt').write_text(traceback.format_exc())
        raise
