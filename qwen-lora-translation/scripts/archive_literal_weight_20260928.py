"""Finalize an already verified experiment; never retrain or rewrite scientific outputs."""
import datetime
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
Q = ROOT / 'reports/literal-weight-queue-20260928-v2'
R = ROOT / 'reports/literal-weight-20260928'
VIZ = Path('/home/researcher/.codex/visualizations/2026/09/21/export-04')


def read(p):
    return json.loads(p.read_text())


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def save(p, value, exclusive=True):
    if exclusive:
        with p.open('x') as f:
            json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write('\n')
    else:
        tmp = p.with_name(p.name + '.archive.tmp')
        tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
        tmp.replace(p)


def item(p):
    return {'path': str(p), 'sha256': sha(p), 'bytes': p.stat().st_size}


def main():
    assert not (Q / 'archive-manifest.json').exists(), 'Already finalized; do not append twice'
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    summary = read(R / 'summary.json')
    audit = read(R / 'independent-audit.json')
    post = read(Q / 'workbook-postcommit-check.json')
    process = read(Q / 'completion-process-check.json')
    frozen = read(Q / 'final-source-check.json')
    review = read(R / 'review-conclusion.json')
    selection = read(R / 'dev-selection.json')
    assert all(x['status'] == 'PASS' for x in [audit, post, process, frozen])
    assert sha(R / 'summary.json') == audit['summary']['sha256']
    assert sha(Path(post['path'])) == post['sha256']
    assert not process['active_literal_weight_computation_processes']
    assert selection['provisional_candidate'] is None
    assert review['model_reviewed_examples'] == 13

    rows = []
    for split, label in [('dev200', '开发200'), ('regression300', '已曝光回归300')]:
        s = summary['splits'][split]
        for arm, name in [('uniform', '普通损失'), ('weighted', '片段权重2'), ('DeepSeek10', 'DeepSeek十轮均值')]:
            metrics = {m: s['comparisons'][m]['DeepSeek10_mean'] if arm == 'DeepSeek10' else s['metrics'][m][arm] for m in ['COMET', 'BLEU', 'chrF']}
            rows.append({'split': label, 'system': name, **metrics})
    table = '| 数据范围 | 系统 | COMET | BLEU | chrF |\n|---|---|---:|---:|---:|\n' + '\n'.join(
        f"| {x['split']} | {x['system']} | {x['COMET']:.6f} | {x['BLEU']:.4f} | {x['chrF']:.4f} |" for x in rows)

    conclusion = f'''\n\n### 最终结果与留档（{now}）

本节更新前述运行快照：两组训练、1000条新生成、1000个完整COMET分数、BLEU/chrF、独立审计和Excel保存均已完成。各256步、8732监督token；没有超容量、截断评分、跳条、空输出或检测到的大量动态变量重复。实际计算进程已退出。

{table}

加权减普通：开发COMET −0.000178、BLEU −0.113336；回归COMET −0.000410、BLEU −0.155076。两个人群的两项配对95%描述区间均跨0，当前没有证明权重2的整体收益，也不能推广成所有片段加权都无效。两组在新回归输出前已按开发规则固定为无候选；未事后按回归改选。新数据包与旧回放包不同，不能把新旧差异全部归因于权重；本轮因果对照仅是同数据的W−U。

加权组确实保住一处明示“轮数3”，普通组漏了3；回归字面待审候选从3条降为2条，这只是规则线索，不能叫错误率。另一开发例中加权组把“backfires spectaculary”变为“法术效果非常惊人”，漏掉反噬，却得到更高COMET。已核对13条示例，保留正例、反例和正常创译/省略的边界；模型阅读不是人工金标。原克隆术循环例两组均恢复完整两段并101token正常EOS，但旧256步回放已修复此例，不能包装成新突破。

三套PNG/SVG、保存后重载的4张Excel图和新表区域均已实际查看。主Excel已备份并原子写回，现80页154图；保留原1353146个单元格及样式、150张图及所有人工评价，新增1000条译文，开发/回归逐条页L列偏好、M列我的评价均留空。提交后ZIP/哈希复核PASS，SHA `{post['sha256']}`。来源91个唯一冻结文件复核无变化。首次表格构建因旧对照别名写错而失败，原表未动；新构建器修复后通过独立XML检查，失败日志保留。

策略：本轮不提升为主候选，也不继续加大权重或延长此分支。下一优先方向是仅在训练池内核对施受关系、否定、成语与术语对应的小批语义/参考质量，先保留原文、原译和判据，再登记对照；不把已曝光验证答案放入训练。尚未开始下一轮训练。300条仍仅作回归，challenge100保持未打开，无新API、模型下载或自动检测。

证据：`reports/literal-weight-20260928/summary.json`、`independent-audit.json`、两个`case-review.json`与`review-conclusion.json`；Excel和来源收据位于`reports/literal-weight-queue-20260928-v2/`。
'''
    d23 = ROOT / 'docs/23-片段加权SFT试验.md'
    assert '### 最终结果与留档' not in d23.read_text()
    with d23.open('a') as f:
        f.write(conclusion)
    d13 = ROOT / 'docs/13-持续训练与筛选记录.md'
    with d13.open('a') as f:
        f.write(f'''\n\n### {now} 片段加权SFT对照完成并留档

- 两臂各256步、8732监督token。1000条新译文和1000个完整COMET分数全部核验，完整BLEU/chrF及按文本组配对区间独立复算PASS；无新输出截断、评分删句或超容量。计算进程实际退出，91个唯一冻结来源SHA无漂移。
- 普通组开发0.846760 / BLEU45.277754 / chrF55.190315；加权0.846582 /45.164417 /55.112678。回归普通0.834250 /47.350029 /58.346325，加权0.833840 /47.194953 /58.265860；DeepSeek十轮回归0.845911 /48.854760 /59.265546。W−U两人群COMET/BLEU区间均跨零；两新端点相对DeepSeek的回归COMET区间仍全负，BLEU区间跨零。没有整体收益或全面超过的证据。
- 开发门槛均失败，无候选决定先于新回归输出冻结，未改选。13个模型核对示例包含真实正例“轮数3”恢复和反例“反噬”遗漏但COMET上涨；不是全体人审、不是人工金标。回归字面疑点3→2不能当错误率。新旧回放数据不同，权重效果只看同数据W−U；旧256步已解决的克隆术循环不算本轮新突破。
- 三套PNG/SVG、12张新Excel区域/保存重载预览实际查看；新增四页、四张原生曲线、1000条译文及L/M共1000个人工输入格。旧1353146单元格/样式、150图及所有评价完整保留。首次表格别名错误只影响新构建器，失败日志保留，修复后独立XML及原子提交后ZIP/哈希PASS。当前80页154图，SHA {post['sha256']}。
- 完整结论docs/23，结果reports/literal-weight-20260928，保存收据queue/workbook-postcommit-check.json。下一方向仅登记：训练池语义与参考质量核对（施受、否定、成语、术语），不继续盲加权或加步数；下一训练未启动，无自动检测/API/下载，challenge100未打开，300条仅为已曝光回归。
''')

    report = f'''# 片段加权SFT：完整结果（2026-09-28）

**已完成训练、全文评分、独立核验、图表与Excel归档。没有证明片段权重2带来整体改善。** 两组使用相同256条真实语料、顺序、父权重、学习率2.5e-6和256次更新，唯一组间变化为指定字面片段的目标token权重1或2。两组各8732监督token。

{table}

两组开发门槛均未通过，回归生成前已冻结无候选；不依据回归重选。W−U的COMET/BLEU描述区间在开发与回归均跨0。300条已经曝光，以上不是新的独立确认。原GRPO父模型在这300条中有一个循环超容量输出，整组COMET留空；不能用可评分子集填补。

加权挽回了一个“轮数3”漏译，但另一例漏掉“反噬”含义，COMET反而上涨。13条模型核对示例已保存，不能当整体人审错误率。新数据包与旧包不同，新旧差别不能完全归因于片段权重。后续优先在训练池核对施受关系、否定、成语及术语；本轮不继续加码，下一轮训练尚未启动。challenge100未打开，无新API、下载或自动检测。

## 可直接查看

- [实验设计与结论](../../docs/23-片段加权SFT试验.md)
- [结果数据](summary.json) / [独立审计](independent-audit.json) / [开发选择](dev-selection.json)
- [开发样例核对](dev200.case-review.json) / [回归样例核对](regression300.case-review.json) / [策略结论](review-conclusion.json)
- 主Excel新增“片段加权结果 / 片段加权训练 / 片段加权开发逐条 / 片段加权回归逐条”，逐条页L偏好/M我的评价供人工填写。保存为80页154图，所有旧内容已核对保留；[保存核验](../literal-weight-queue-20260928-v2/workbook-postcommit-check.json)。

## 图表

![全部指标](literal-weight-scores.png)

开发200与回归300分别展示，纵轴独立；父模型回归COMET缺失有上述明确原因，未填0。DeepSeek为原十轮缓存均值。

![配对差值](literal-weight-intervals.png)

按文本组重采样的95%区间是探索性描述，包含不利结果；反复探索后不作为最终胜出认证。

![训练与验证曲线](literal-weight-training.png)

两条训练loss目标不同，按各自分母计算，不直接以高低判断翻译优劣；验证loss均为同一普通交叉熵。原始日志、SVG和绘图来源哈希一并保留。
'''
    with (R / 'README_ZH.md').open('x') as f:
        f.write(report)

    status_path = ROOT / 'status.json'
    status = read(status_path)
    save(Q / 'status-before-final-archive.json', status)
    status.update(stage='LITERAL_WEIGHT_COMPLETE_ARCHIVED', design='EXPLORATORY_LITERAL_LOSS_ABLATION_COMPLETE', updated_date=now[:10], updated_utc=now,
        last_verified_utc=now, active_run=None, training='BOTH_LITERAL_WEIGHT_ARMS_COMPLETE_256_STEPS_AUDITED',
        automatic_evaluation='LITERAL_WEIGHT_COMPLETE_1000_FULL_COMET_BLEU_CHRF', adapter_generation='LITERAL_WEIGHT_BOTH_FULL_200_DEV_AND_300_EXPOSED_REGRESSION_COMPLETE',
        latest_training_report='reports/literal-weight-queue-20260928-v2/training-audit.json',
        latest_validation_report='reports/literal-weight-20260928/summary.json', latest_complete_report='reports/literal-weight-20260928/summary.json',
        next_action='Prioritize training-pool-only semantic/reference audit; no next training started. No recurring automation.',
        notes_scope='Historical notes preserve earlier states. Current stage, literal_weight and independent_test300 define present scope; test300 is now exposed regression only.')
    status['literal_weight'].update(status='COMPLETE_AUDITED_ARCHIVED', queue_pid=None, child_pid=None, last_actual_check_utc=process['utc'],
        new_quality_scores='COMPLETE_1000_FULL_COMET_BLEU_CHRF', new_generations=1000, new_COMET_scores=1000,
        independent_audit='PASS', development_choice=None, development_decision=selection['decision'], regression_reselection=False,
        model_reviewed_examples=13, human_review='NOT_RUN', further_training='NOT_STARTED', goal_achieved=False,
        test300_scope='EXPOSED_REGRESSION_ONLY', workbook_archive=post,
        archive_receipt='reports/literal-weight-queue-20260928-v2/archive-manifest.json',
        conclusion=review['aggregate_conclusion'], next_candidate=review['strategy'])
    save(status_path, status, exclusive=False)
    state = read(Q / 'state.json')
    state.update(utc=now, stage='ARCHIVED', queue_pid=None, child_pid=None, actual_process_check='completion-process-check.json',
        archive='archive-manifest.json', workbook_sha256=post['sha256'], new_generations=1000, new_COMET_scores=1000)
    save(Q / 'state.json', state, exclusive=False)

    source = {
        'label':'本地冻结结果与独立审计',
        'files':[{'label':n} for n in ['literal-weight-20260928/summary.json','independent-audit.json','dev-selection.json','review-conclusion.json','workbook-postcommit-check.json']],
        'executedAt':now,
        'metricDefinitions':[
            {'label':'COMET','definition':'每系统完整300条句分均值，全部译文完整评分。'},
            {'label':'BLEU','definition':'SacreBLEU中文分词，完整300条语料分数。'},
            {'label':'DeepSeek十轮','definition':'同一300条、同一条件的十轮原缓存，先算各轮语料指标，再取均值；本轮无新API。'}],
        'filters':['两组相同256条真实数据、256次更新、8732监督token，唯一区别是指定片段权重1或2。','开发200条；下表为已曝光回归300条。'],
        'caveats':['本轮1000条新译文和1000个新COMET分数完整核验。','开发门槛均失败，回归生成前冻结无候选；未用回归改选。','加权减普通的开发及回归COMET/BLEU区间均跨0；未证明整体增益。','300条已曝光，不是新的独立确认；challenge未打开。','13个模型核对样例是例证，不是整体人类质量认证。'],
        'evidenceFlow':[
            {'kind':'validation','title':'计算与来源核查','detail':'核对1000条原始ID/全文、全部评分映射、BLEU/chrF及配对区间；91个唯一冻结来源SHA无漂移。'},
            {'kind':'validation','title':'Excel保存','detail':'80页154图；保留所有旧内容与人工评价，新增开发/回归L偏好/M笔记。备份原子提交、独立XML、保存重载视觉和提交后ZIP/哈希核查均通过。'}]}
    payload={'schemaVersion':1,'items':[{'id':'literal-weight-completed','title':'片段加权对照：完整回归结果','queries':[{'id':'complete-paired-populations','source':source,
        'columns':[{'field':k,'label':v} for k,v in [('system','系统'),('COMET','COMET'),('BLEU','BLEU'),('chrF','chrF')]],
        'rows':[{k:v for k,v in x.items() if k!='split'} for x in rows if x['split']=='已曝光回归300'],
        'preview':{'kind':'aggregate','note':'三个系统各完整300条的聚合分数；DeepSeek为十轮均值。','totalRows':3}}]}]}
    save(VIZ / 'literal-weight-completed-20260928.json', payload)

    paths = {Path(__file__).resolve(), ROOT/'configs/literal_weight_v2_20260928.json', status_path, d13, d23}
    for directory in [R, Q]:
        paths.update(p for p in directory.iterdir() if p.is_file() and not p.name.startswith('.'))
    for name in ['uniform','weighted','generation']:
        paths.update(p for p in (ROOT/f'runs/2026-09-28_literal_weight_{name}_01').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    manifest={'status':'COMPLETE_AUDITED_ARCHIVED','utc':now,'training_arms':2,'steps_per_arm':256,'supervised_tokens_per_arm':8732,
        'new_generations':1000,'new_COMET_scores':1000,'model_reviewed_examples':13,'human_review':'NOT_RUN','challenge_opened':False,
        'recurring_monitoring':False,'new_API_calls':0,'next_training':'NOT_STARTED','dev_candidate':None,'goal_achieved':False,
        'workbook':post,'frozen_source_check':frozen,'files':[item(p) for p in sorted(paths)]}
    save(Q / 'archive-manifest.json',manifest)
    print(json.dumps({'status':manifest['status'],'files_archived':len(paths),'workbook_sha256':post['sha256'],'scores':rows},ensure_ascii=False))


if __name__ == '__main__':
    main()
