"""Descriptive summaries of fixed extensions; semantic matching is auxiliary only."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from extension_support import load_cases, seal, sha, write_json


def csv_file(path,rows):
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)


def summarize(rows):
    values=[r['distribution_vs_baseline']['kl_clean_to_changed'] for r in rows]
    out={'records':len(rows),'output_changed':sum(r['output_changed'] for r in rows),
         'mean_first_kl':float(np.mean(values)),'median_first_kl':float(np.median(values)),
         'median_max_logit_error':float(np.median([r['distribution_vs_baseline']['max_logit_error'] for r in rows])),
         'eos_outputs':sum(r['generation']['stop_reason']=='eos' for r in rows)}
    if 'delta_candidate_margin' in rows[0]:
        out.update(mean_delta_margin=float(np.mean([r['delta_candidate_margin'] for r in rows])),
                   mean_absolute_delta_margin=float(np.mean([abs(r['delta_candidate_margin']) for r in rows])),
                   mean_delta_mean_margin=float(np.mean([r['delta_mean_candidate_margin'] for r in rows])))
    return out


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True);args=parser.parse_args()
    run=args.run.resolve();analysis=run/'analysis_v1'
    if analysis.exists():raise FileExistsError('Use a new analysis version')
    audit=json.loads((run/'independent-audit.json').read_text());assert audit['status']=='PASS'
    protocol=json.loads((run/'frozen/protocol.json').read_text());kind=protocol['kind']
    cases={c['id']:c for c in load_cases(run)}
    rows=[json.loads(x) for x in (run/'results.jsonl').read_text().splitlines()]
    baselines={r['sample_id']:r for r in rows if r['phase']=='baseline'}
    groups=defaultdict(list);by_lemma=defaultdict(list);review=[]
    for row in rows:
        case=cases[row['sample_id']];text=row['generation']['text']
        review.append({'record_id':row['record_id'],'sample_id':row['sample_id'],'split':case['split'],
                       'source':case['source_original'],'lemma':case['lemma'],'sense':case['sense'],
                       'condition':row['condition_kind'],'layer':row['layer'],'alpha':row['alpha'],
                       'baseline':baselines[row['sample_id']]['generation']['text'],'output':text,
                       'aux_accepted_form_match':any(x in text for x in case['accepted_sense_examples']),
                       'aux_competing_form_match':any(x in text for x in case['competing_sense_examples']),
                       'stop_reason':row['generation']['stop_reason'],'human_sense_verdict':'','human_reason':''})
        if row['phase']=='baseline':continue
        label=(row['phase'],row['condition_kind'],row['layer'],row['alpha'],case['split'])
        groups[label].append(row);by_lemma[(*label[:4],case['lemma'])].append(row)
    summaries=[dict(zip(['phase','condition','layer','alpha','split'],key),**summarize(values)) for key,values in sorted(groups.items())]
    lemmas=[dict(zip(['phase','condition','layer','alpha','lemma'],key),**summarize(values)) for key,values in sorted(by_lemma.items())]
    analysis.mkdir();shutil.copy2(Path(__file__),analysis/'analyze_extensions.py')
    csv_file(analysis/'condition-summary.csv',summaries);csv_file(analysis/'per-lemma.csv',lemmas)
    csv_file(analysis/'all-output-review.csv',review)
    changed=[r for r in review if r['output']!=r['baseline']]
    write_json(analysis/'changed-outputs.json',changed)
    summary={'kind':kind,'records':len(rows),'cases':len(cases),'audit_checks':audit['checks'],
             'conditions':summaries,'limits':['Same exposed synthetic cases; no new independent holdout.',
             'First-token KL and candidate margins measure model distributions, not translation accuracy.',
             'Auxiliary substring labels are not human-certified semantic judgments.',
             'Final-readout restoration is an architectural first-token control; it does not restore all cached history.']}
    write_json(analysis/'summary.json',summary)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':160})
    if kind!='restoration':
        fig,axes=plt.subplots(1,2,figsize=(10,3.8),layout='constrained')
        names=['target','function_word','readout'];xs=np.arange(3);colors=['#148f89','#db8843']
        for index,setting in enumerate(protocol['settings']):
            selected=[next(r for r in summaries if r['condition']==name and r['layer']==setting['layer'] and r['alpha']==setting['alpha'] and r['split']=='validation') for name in names]
            label=f"L{setting['layer']} × {setting['alpha']}"
            axes[0].bar(xs+(index-.5)*.34,[r['output_changed'] for r in selected],.34,label=label,color=colors[index])
            metric='mean_absolute_delta_margin' if kind=='replication' else 'mean_first_kl'
            axes[1].bar(xs+(index-.5)*.34,[r[metric] for r in selected],.34,label=label,color=colors[index])
        axes[0].set_ylabel('Changed outputs / 24 reused validation cases');axes[0].set_ylim(0,24)
        axes[1].set_ylabel('Mean |candidate-margin change|' if kind=='replication' else 'Mean first-token KL')
        for ax in axes:ax.set_xticks(xs,names);ax.legend(frameon=False)
        fig.suptitle('7B fixed-condition word replication' if kind=='replication' else '1.5B full-sentence task transfer')
    else:
        fig,axes=plt.subplots(1,2,figsize=(10,4.2),layout='constrained');modes=['none','norm','direction','full']
        colors=['#7d8794','#9a77b5','#148f89','#3976b0'];xs=np.arange(2)
        for ax,role in zip(axes,['source','readout']):
            for j,mode in enumerate(modes):
                values=[]
                for setting in protocol['settings']:
                    matching=[r for r in rows if r['phase']=='restoration' and r['restore_role']==role and r['restore_mode']==mode and r['layer']==setting['layer'] and r['alpha']==setting['alpha']]
                    values.append(float(np.median([r['distribution_vs_baseline']['max_logit_error'] for r in matching])))
                ax.bar(xs+(j-1.5)*.19,values,.19,label=mode,color=colors[j])
            ax.set_xticks(xs,[f"L{s['layer']} × {s['alpha']}" for s in protocol['settings']]);ax.set_title('After scaled block: source' if role=='source' else 'After block15: readout')
            ax.set_ylabel('Median max first-logit error from clean');ax.legend(frameon=False,ncol=2)
        fig.suptitle('1.5B norm/direction restoration; 60 reused cases per bar')
    fig.savefig(analysis/'comparison.png',dpi=180);fig.savefig(analysis/'comparison.svg');plt.close(fig)
    table=['| 条件 | 分组 | 输出变化 | 首token KL均值 |','|---|---|---:|---:|']
    for row in summaries:
        if row['split']!='validation':continue
        table.append(f"| {row['condition']}，L{row['layer']} × {row['alpha']} | 沿用验证词 | {row['output_changed']}/{row['records']} | {row['mean_first_kl']:.6g} |")
    title={'replication':'7B 固定条件复验','sentence':'整句翻译迁移（1.5B）','restoration':'模长与方向恢复（1.5B）'}[kind]
    chinese='[English](README.md) | 中文\n\n# '+title+'\n\n'
    chinese+=f"本批完成{len(cases)}条合成样本、{len(rows)}条设计记录；独立设计／数值核查{audit['checks']}项通过。\n\n"
    chinese+='\n'.join(table)+'\n\n![对照](comparison.png)\n\n'
    chinese+='沿用已暴露的样本，不是新的独立测试集；未开展独立人工语义认证。输出文字改变和首token分布改变不等于质量提升。整句任务不使用词级候选首词评分；词形匹配只作辅助。恢复实验的最终读出对照只恢复首token读出，不恢复所有历史KV；局部恢复也不证明方向只编码词义。\n\n'
    chinese+='[逐条输出与空白人工评价列](all-output-review.csv) · [分条件统计](condition-summary.csv) · [按词汇总](per-lemma.csv) · [变化输出](changed-outputs.json) · [独立核查](../independent-audit.json)\n'
    (analysis/'README_ZH.md').write_text(chinese)
    english='English | [中文](README_ZH.md)\n\n# '+kind+' extension\n\n'
    english+=f"Completed {len(cases)} synthetic cases, {len(rows)} design records and {audit['checks']} independent numerical/design checks.\n\n"
    english+='![Comparison](comparison.png)\n\nReused exposed cases, not a new independent holdout. No independent human semantic certification. Output changes, first-token KL and candidate margins are not accuracy. Full-sentence output does not use word-candidate scores at the sentence start. Final-readout restoration controls the first readout, not all KV history.\n\n'
    english+='[All outputs / blank human columns](all-output-review.csv) · [Conditions](condition-summary.csv) · [Per lemma](per-lemma.csv) · [Changed outputs](changed-outputs.json) · [Audit](../independent-audit.json)\n'
    (analysis/'README.md').write_text(english)
    write_json(analysis/'analysis-receipt.json',{'source_results_sha256':sha(run/'results.jsonl'),
                'source_audit_sha256':sha(run/'independent-audit.json'),'analysis_code_sha256':sha(analysis/'analyze_extensions.py'),
                'method':'Unweighted descriptive summaries; no inferential p-values or quality-superiority claim.'})
    seal(run,Path.cwd().resolve(),validation='NUMERICAL_DESIGN_PASS_HUMAN_SEMANTICS_NOT_RUN')
    print(json.dumps({'analysis':str(analysis),'records':len(rows),'changed_output_rows':len(changed)}))


if __name__=='__main__':main()
