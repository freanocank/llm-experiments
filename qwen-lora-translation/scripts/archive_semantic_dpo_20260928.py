"""Archive only after computations, qualitative review and workbook commit verify."""
from semantic_dpo_support_v2_20260928 import *

VIZ=Path('/home/researcher/.codex/visualizations/2026/09/21/export-04')

def main():
    assert not (QUEUE/'archive-manifest.json').exists()
    cfg=read(PROTOCOL); summary=read(REPORT/'summary.json'); audit=read(REPORT/'independent-audit.json')
    post=read(QUEUE/'workbook-postcommit-check.json'); processes=read(QUEUE/'completion-process-check.json')
    sources=read(QUEUE/'final-source-check.json'); review=read(REPORT/'review-conclusion.json')
    for data in [audit,post,processes,sources]:assert data['status']=='PASS'
    assert not processes['active_semantic_dpo_computation_processes']
    assert sha(Path(post['path']))==post['sha256']
    assert sha(REPORT/'summary.json')==audit['summary']['sha256']
    assert review['human_review']=='NOT_RUN' and review['model_reviewed_examples']>0
    stamp=utc(); rows=[]
    for split,title in [('dev200','开发200'),('regression300','已暴露回归300')]:
        d=summary['splits'][split]
        for arm,label in [('G_parent','原GRPO起点'),('sft','27条正例SFT'),('dpo','27对DPO'),('DeepSeek10','DeepSeek十轮均值')]:
            rows.append({'population':title,'system':label,**{m:d['comparisons'][m]['DeepSeek10_mean'] if arm=='DeepSeek10' else d['metrics'][m][arm] for m in ['COMET','BLEU','chrF']}})
    fmt=lambda x:'未能完整评分' if x is None else f'{x:.6f}'
    table='| 范围 | 系统 | COMET | BLEU | chrF |\n|---|---|---:|---:|---:|\n'+'\n'.join('| '+' | '.join([r['population'],r['system'],*[fmt(r[m]) for m in ['COMET','BLEU','chrF']]])+' |' for r in rows)
    training={a:read(ROOT/spec['run']/'outputs/result.json') for a,spec in cfg['arms'].items()}
    fit={a:read(ROOT/spec['run']/'outputs/training-pair-fit.json') for a,spec in cfg['arms'].items()}
    conclusion=f'''\n\n## 最终结果与留档（{stamp}）

两组各54次正式更新，均完整学习27条原译两遍、3056个正例token；DPO另优化3032个历史负例token。两组参考概率、起点权重、数据顺序完全一致，独立训练审计通过。首次尝试在正式更新前因原生/可求导路径概率不一致而失败，原始输入、错误与诊断均保留。第二次统一训练和参考为FP32/TF32关闭，推理/验证维持原生混合精度TF32开启；27/54节点与终点重新加载验证均完成，未按验证结果挑换终点。

完整生成{summary['full_new_outputs']}条新译文，获得{summary['actual_new_COMET_scores']}个全文COMET分数，所有系统完整BLEU/chrF。COMET缺失采用整系统暂缓，未截断、替换分数或删句计算。ID、原文、参考、译文、评分、配对组bootstrap区间与全部冻结来源独立核验。

{table}

{review['aggregate_conclusion']}

开发结论：{summary['dev_selection']['decision']}，候选为{summary['dev_selection']['provisional_candidate']}。该决定早于新的回归生成，回归不改选。原test300已经曝光，只作回归；challenge100未打开。上表不是新的独立测试确认。

普通原生200条验证loss：起点{training['sft']['initial_valid_loss']:.8f}，SFT终点{training['sft']['final_valid_loss']:.8f}，DPO终点{training['dpo']['final_valid_loss']:.8f}。训练对偏好margin为正：SFT {fit['sft']['positive_margins']}/27，DPO {fit['dpo']['positive_margins']}/27。训练拟合不等于泛化。54次更新耗时SFT {training['sft']['update_seconds']:.1f}秒、DPO {training['dpo']['update_seconds']:.1f}秒，仅含更新与步骤内概率诊断；Metal峰值分别{training['sft']['peak_metal_gb']:.2f}/{training['dpo']['peak_metal_gb']:.2f} GB，设置的16GiB是MLX回收阈值而非硬上限；两组均正常完成，未发生内存失败。

核对{review['model_reviewed_examples']}个模型分析示例，说明：{review['example_summary']}。不是人工金标、不是总体语义错误率。训练对已加入Excel，保留原译、历史负例、筛选理由和人工复核格，未把助手判断写成人工评价。

{review['strategy']}

三套PNG/SVG图、六张新增Excel原生图及所有新增页均已实际查看。主表已备份并原子提交，现{post['sheets']}页{post['charts']}图；原有内容和人工评价通过全单元格/样式/原图/批注/验证规则核对。新增开发/回归L/M共1000个人工输入格及训练对H/I共54格。保存后ZIP与SHA复核：{post['sha256']}。无新API、模型下载、自动监控或发布。
'''
    doc=ROOT/'docs/24-语义偏好DPO试验.md'
    original_doc=doc.read_text()
    assert '## 最终结果与留档' not in original_doc
    save(QUEUE/'protocol-doc-before-final-archive.json',{'source':item(doc),'text':original_doc},exclusive=True)
    original_doc=original_doc.replace('当前状态：数据与执行代码准备完毕；GPU 公式、梯度和保存恢复核验由每组运行时执行，尚未称通过。',
        '当前状态：两组训练、1000条译文及评分、独立核验、图表与Excel留档均已完成。最终数值及限制见本文末尾。\n\n下方实验设计和技术修正保留启动时的登记内容。')
    doc.write_text(original_doc+conclusion)
    with (ROOT/'docs/13-持续训练与筛选记录.md').open('a') as f:
        f.write(f'\n\n### {stamp} 语义偏好DPO小试完成\n\n'+review['aggregate_conclusion']+'\n\n'+table+'\n\n'+review['strategy']+f'\n\n两组各54步、3056正例token，DPO另3032负例token。首次失败0正式更新保留，FP32匹配参考路径修正后所有公式/496个适配器梯度/重载检查通过。{summary["full_new_outputs"]}条新生成与{summary["actual_new_COMET_scores"]}个全文COMET分数及BLEU/chrF独立审计通过；{review["model_reviewed_examples"]}条模型分析，人工评价仍空。图表实际查看，Excel新增5页6图，当前{post["sheets"]}页{post["charts"]}图，所有原内容和手工评价保留。完整报告reports/semantic-dpo-20260928-v2，协议与结论docs/24。已暴露300条仅回归，challenge封存，无API/下载/自动检测，未启动下一轮。\n')
    (REPORT/'README_ZH.md').write_text('# 语义偏好训练对照\n\n'+review['aggregate_conclusion']+'\n\n'+table+'\n\n'+review['strategy']+'\n\n27对助手筛选、一个起点及数据顺序的小试；300条已曝光，不是新独立测试。完整过程和失败见[实验记录](../../docs/24-语义偏好DPO试验.md)。\n\n![全文评分](semantic-dpo-scores.png)\n\n![配对差值及描述区间](semantic-dpo-intervals.png)\n\n![全部训练轨迹](semantic-dpo-training.png)\n\n主Excel新增语义偏好结果、训练、开发逐条、回归逐条、训练对5页。L/M和训练对H/I保留人工输入。\n')
    state=read(QUEUE/'state.json');state.update(stage='ARCHIVED',utc=stamp,queue_pid=None,child_pid=None,archive='archive-manifest.json',workbook_sha256=post['sha256']);save(QUEUE/'state.json',state)
    status=read(ROOT/'status.json');save(QUEUE/'status-before-final-archive.json',status,exclusive=True)
    status.update(stage='SEMANTIC_PREFERENCE_COMPLETE_ARCHIVED',updated_utc=stamp,last_verified_utc=stamp,active_run=None,
        latest_training_report=str((QUEUE/'training-audit.json').relative_to(ROOT)),latest_validation_report=str((REPORT/'summary.json').relative_to(ROOT)),
        latest_complete_report=str((REPORT/'summary.json').relative_to(ROOT)),next_action=review['strategy'],
        training='SEMANTIC_SFT_AND_DPO_COMPLETE_54_EACH',automatic_evaluation='SEMANTIC_FULL_METRICS_AUDITED',adapter_generation='BOTH_DEV200_AND_EXPOSED_REGRESSION300_COMPLETE',
        notes_scope='Semantic preference is the latest complete pilot. Historical notes preserve prior experiments. test300 is exposed regression only.')
    status['semantic_preference'].update(stage='COMPLETE_AUDITED_ARCHIVED',queue_pid=None,child_pid=None,new_outputs=summary['full_new_outputs'],
        new_COMET_scores=summary['actual_new_COMET_scores'],dev_candidate=summary['dev_selection']['provisional_candidate'],human_review='NOT_RUN',
        workbook_archive=post,independent_audit='PASS',model_reviewed_examples=review['model_reviewed_examples'],goal_achieved=False,
        further_training='NOT_STARTED',last_actual_check_utc=processes['utc'],archive=str((QUEUE/'archive-manifest.json').relative_to(ROOT)))
    save(ROOT/'status.json',status)
    payload={'schemaVersion':1,'items':[{'id':'semantic-dpo-results','title':'同数据SFT与DPO：完整对照结果','queries':[{
        'id':'semantic-complete-populations','source':{'label':'本地冻结实验结果','executedAt':stamp,
            'files':[{'label':n} for n in ['semantic-dpo-20260928-v2/summary.json','independent-audit.json','review-conclusion.json','workbook-postcommit-check.json']],
            'metricDefinitions':[{'label':'COMET','definition':'每系统全文句分均值；超容量时暂缓整个系统分数。'},
                {'label':'BLEU','definition':'SacreBLEU中文分词的完整语料分数；DeepSeek先算各轮再取十轮均值。'}],
            'filters':['相同27条真实项目参考，每组54次更新，DPO额外使用历史错误译文。','开发200条与已暴露回归300条，原提示和原生推理设置保持一致。'],
            'caveats':['27对由助手筛选，非人工真值或语料错误率估计。','300条已曝光，不是新的独立确认；challenge保持封存。',review['aggregate_conclusion']],
            'evidenceFlow':[{'kind':'validation','title':'公式与运行核验','detail':'保留首次0正式更新的失败；统一FP32参考和训练概率路径后，全部496个适配器梯度、重置/重载及54步记录核验通过。'},
                {'kind':'validation','title':'完整结果与留档','detail':f'{summary["full_new_outputs"]}条新译文的原始输出与指标映射已核验。Excel现{post["sheets"]}页{post["charts"]}图，原人工评价完整保留。'}]},
        'columns':[{'field':k,'label':v} for k,v in [('population','范围'),('system','系统'),('COMET','COMET'),('BLEU','BLEU'),('chrF','chrF')]],
        'rows':[r for r in rows if r['system']!='原GRPO起点'], 'preview':{'kind':'aggregate','note':'各系统全量聚合指标；DeepSeek为原十轮缓存均值。','totalRows':6}}]}]}
    save(VIZ/'semantic-dpo-completed-20260928.json',payload,exclusive=True)
    paths={Path(__file__).resolve(),PROTOCOL,doc,ROOT/'docs/13-持续训练与筛选记录.md',ROOT/'status.json'}
    for directory in [QUEUE,REPORT]:paths.update(p for p in directory.iterdir() if p.is_file() and not p.name.startswith('.'))
    paths.update(p for p in (QUEUE/'workbook-qa-first-stage').iterdir() if p.is_file())
    paths.add(VIZ/'semantic-dpo-completed-20260928.json')
    for spec in cfg['arms'].values():paths.update(p for p in (ROOT/spec['run']).rglob('*') if p.is_file())
    paths.update(p for p in (ROOT/cfg['generation_run']).rglob('*') if p.is_file())
    for p in (ROOT/'scripts').glob('*semantic*dpo*20260928.py'):paths.add(p)
    manifest={'status':'COMPLETE_AUDITED_ARCHIVED','utc':stamp,'training_arms':2,'steps_per_arm':54,'chosen_tokens_per_arm':3056,
        'DPO_rejected_tokens':3032,'new_outputs':summary['full_new_outputs'],'new_COMET_scores':summary['actual_new_COMET_scores'],
        'model_reviewed_examples':review['model_reviewed_examples'],'human_review':'NOT_RUN','challenge_opened':False,
        'recurring_monitoring':False,'new_API_calls':0,'next_training':'NOT_STARTED','goal_achieved':False,
        'workbook':post,'frozen_sources':sources,'files':[item(p) for p in sorted(paths)]}
    save(QUEUE/'archive-manifest.json',manifest,exclusive=True)
    print({'status':manifest['status'],'archived_files':len(paths),'new_outputs':summary['full_new_outputs'],'workbook_sha256':post['sha256']})

if __name__=='__main__':main()
