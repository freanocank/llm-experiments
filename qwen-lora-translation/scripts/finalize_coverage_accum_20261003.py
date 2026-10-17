"""Finalize audited experiment records without changing frozen science."""
import copy
import hashlib
import re
import subprocess
import zipfile
from coverage_accum_support_20261003 import *


def main():
    check_frozen()
    audit = read(REPORT/'independent-audit.json')
    book = read(QUEUE/'workbook-postcommit-check.json')
    review = read(REPORT/'review-conclusion.json')
    assert audit['status'] == book['status'] == 'PASS'
    assert review['assistant_examples_reviewed'] == 19 and not review['human_gold']
    assert read(REPORT/'figure-source.json')['visual_review'] == 'PASS'
    assert item(Path(book['path']))['sha256'] == book['sha256']
    # This is an actual process check, not a saved-state assertion.
    result = subprocess.run(['ps','-p','45493','-o','pid,ppid,etime,command'],capture_output=True,text=True)
    assert result.returncode == 1 and result.stdout.strip() == 'PID  PPID ELAPSED COMMAND'
    save(QUEUE/'completion-process-check.json',{'utc':utc(),'queue_pid':45493,
        'ps_exit_code':result.returncode,'actual_ps_output':result.stdout,'queue_exited':True},exclusive=True)
    summary = read(REPORT/'summary.json')
    lines = ['# 有效批次2：SFT与DPO完整结果（版本20261003）','',
        '计算、独立核验、19条助手示例核对及Excel留档均完成。没有端点通过原定开发门槛，未宣布超过DeepSeek。',
        '训练登记在2026-10-03，留档完成于2026-10-04北京时间；文件版本日期保留登记日期。','',
        '| 范围 | 系统 | COMET | BLEU | chrF |','|---|---|---:|---:|---:|']
    keys=[('batch1_sft','原batch1 SFT'),('batch1_dpo','原batch1 DPO'),('sft','新batch2 SFT'),('dpo','新batch2 DPO')]
    for split,label in [('dev200','开发200'),('regression300','已暴露回归300')]:
        data=summary['splits'][split]
        for key,name in keys:
            values=[data['metrics'][m][key] for m in ['COMET','BLEU','chrF']]
            lines.append(f'| {label} | {name} | {values[0]:.6f} | {values[1]:.6f} | {values[2]:.6f} |')
        ds=[data['comparisons'][m]['DeepSeek10_mean'] for m in ['COMET','BLEU','chrF']]
        lines.append(f'| {label} | DeepSeek十轮均值 | {ds[0]:.6f} | {ds[1]:.6f} | {ds[2]:.6f} |')
    lines += ['', '## 如何解读','',
        'DPO相对batch1三项点值在两个范围均回升；但COMET与BLEU的四个配对95%描述区间均跨零。回归chrF差+0.485918，区间[0.088344,0.950199]，也不能由这一项宣称整体胜出。',
        '新DPO回归相对DeepSeek：COMET差−0.010033，区间[−0.017895,−0.002818]；BLEU差−1.356795，区间[−3.513600,0.742820]。开发COMET超过DeepSeek的点值不构成全面领先。开发和回归均已多次探索，区间仅描述，不是新独立确认；challenge100未打开。',
        '两组都未通过开发COMET与BLEU不低于父模型的预登记点值门槛；选择在新回归生成前冻结为空。极小门槛差并不自动等于统计退化。',
        '新两组1000条全文生成和1000个COMET分数完整核验；无截断、跳条或补造分数。历史G750在回归出现超容量循环，其整组COMET仍保留为空，不删一条重算。','',
        '## 逐条证据','',
        '- 新DPO恢复联合奥法/管理挑战的两枚图标，但英文技能名与中文重复仍在；该条贡献对batch1 DPO回归COMET净增量约76.00%。另一奥法/谋略组合仍丢图标。',
        '- 新DPO在雷击文本丢掉火焰和破坏细节，在宫廷法师反问中省掉should；新SFT出现一条克隆变量重复、正常EOS但几乎无正文。重复条目贡献新SFT回归COMET下降约87.65%。',
        '- 出力/尽职责、一文不值/毫无价值等可接受措辞差能伴随大COMET变化，不能把单条分差等同准确率。原译也存在上下文与主语疑点。',
        '19个示例按事先固定规则选取，既含改善也含退化；是说明性助手阅读，不是独立人审或总体错误率。候选文件保留当时PENDING记录，实际结果在两个case-review.json及review-conclusion.json。','',
        '## 实际训练与资源','',
        '同44对真实语料、G750起点、全32层rank16、scale20、学习率1e-6、clip1；SFT与标准DPO beta0.1各看两遍，微批1、累积2。88次样本曝光、44次Adam更新；22步只诊断，44步端点固定。与原batch1同时改变更新频率，不能单独归因于裁剪。',
        '每条先求未裁剪梯度，平均两条后仅做一次全局裁剪。SFT目标是两条各自completion平均NLL的算术平均，DPO内部回答logp仍求和。训练FP32/TF32=0，评分与原生生成精度分开。短、最长638序列496个梯度核对通过；最长DPO平均梯度最大差2.3842e-7、相对L2差4.3321e-8，原1e-5容差不放宽。首次正式更新所有adapter和Adam与丢弃探针一致，重载与完整200验证通过。',
        '两组各6888原译监督token；DPO另优化6678负例token。验证loss：SFT 1.234711→1.227330，DPO 1.234711→1.223894。两组44次更新均发生clip，裁剪前范数SFT12.752–49.713、DPO28.553–124.738；训练margin44对全正不证明未见文本质量。',
        '更新计时SFT185.40秒、DPO375.13秒，含目标诊断，不含启动、探针和原生验证。新实现把辅助logp合并到求梯度前向，原batch1有额外诊断前向，不能把耗时差单独归因于batch。',
        '累计Metal峰值SFT39.850GB、DPO47.196GB含独立两损失长序列探针，首次正式更新前已达该峰值；不是顺序训练的瞬时占用。完整训练和评分未出现OOM。Excel首次构建触及Node默认4GB堆上限、未写主表；同构建器仅使用进程级12GB堆上限后完成，原科学结果未改。','',
        '## 后续方向：已分析，尚未运行','',
        '这44对中27条正例含方括号调用，16条含样式标记，但技能图标正例为0。现有完整SFT训练区有真实图标语料；优先检查这些语料与历史候选的来源、译文语义和标记一致性，再登记新训练包。不得复制开发或回归原文、参考、逐条修订到训练区。',
        '下一组候选方向是固定偏好对的纯DPO，对照DPO加独立真实语料回放。回放取自原训练区，覆盖稀有结构与普通译文；这是内容/结构保持方案，与之前仅对同一chosen加入NLL保持项不同。先完成训练池复核，再冻结回放构成、系数、更新次数和技术探针；这些新值尚未登记或执行，不能写成完成。',
        '原片段权重2和同chosen保持项都已有负结果，因此不原样重跑、不直接增加轮数或盲扫beta。保留当前端点作实验比较，未晋级或替换父模型。','',
        '## 留档位置','',
        '- summary.json、independent-audit.json：完整分数与独立复算。',
        '- dev200/regression300.comparison.json：原文、参考和全部冻结对照。',
        '- coverage-scores/intervals/training.png与.svg：实际查看的科学图及来源哈希。',
        '- ../coverage-accum-queue-20261003：来源冻结、技术审计、失败与Excel收据。',
        '- 主Excel新增有效批次结果/训练/开发逐条/回归逐条/数据五页六图；逐条L列选偏好、M列写评价，训练数据J/K列供复核，1088个新人工输入格保持空白。',
        f'- 主Excel当前{book["sheets"]}页、{book["charts"]}原生图；旧{book["old_cells_and_styles_preserved"]}个单元格/样式、172图和人工笔记均保留。SHA256 {book["sha256"]}。',
        '无新API、下载、外部服务、自动检测或发布。语料和权重的授权范围沿用项目既有声明；资料包是本地实验留档，不代表已获公开发布授权。','']
    (REPORT/'README_ZH.md').write_text('\n'.join(lines))
    cfg=read(PROTOCOL)
    original=read(ROOT/cfg['arms']['sft']['package']/'preference-pairs.json')
    coverage={'pairs':len(original),'bracket_positive_rows':sum(bool(re.search(r'\[[^\]]+\]',r['project_target'])) for r in original),
        'icon_positive_rows':sum(bool(re.search(r'@[A-Za-z0-9_]+!',r['project_target'])) for r in original),
        'style_positive_rows':sum(bool(re.search(r'#(?:EMP|[A-Za-z0-9]+|!)',r['project_target'])) for r in original)}
    save(REPORT/'next-direction-analysis.json',{'utc':utc(),'status':'PROPOSAL_NOT_RUN',
        'sources':[item(REPORT/'summary.json'),item(REPORT/'review-conclusion.json'),item(ROOT/cfg['arms']['sft']['package']/'preference-pairs.json')],
        'training_only_coverage_cues':coverage,'cues_are_not_semantic_gold':True,
        'candidate':'pure DPO versus DPO plus disjoint training-only real-data replay',
        'before_training':['check original training-only source/target and literal validity','freeze replay mix, coefficient, update budget, starting policy and reference','run numerical, replay/reload and memory probes before formal updates'],
        'not_repeating':['same-chosen alpha1 retention unchanged','literal-only weight2 unchanged','blind extra epochs or beta sweep'],
        'new_data_selected':False,'new_training_started':False,'reference_or_regression_targets_used':False,'challenge_opened':False},exclusive=True)
    note=f'''\n\n## {utc()} 有效批次2完成与留档\n\n同44对、两遍88次样本曝光，每两条未裁剪梯度平均后仅裁剪一次，各44次Adam更新。SFT/DPO短及最长638序列496项平均梯度核对、可逆更新、首次更新重放和原生200验证均PASS，原容差不放宽。各6888原译token，DPO另6678负例token；固定44步，22仅诊断。\n\n开发SFT 0.847061／46.440653／55.777527，DPO 0.848503／45.953587／55.406990；暴露回归SFT 0.833762／47.306063／58.188176，DPO 0.835878／47.497965／58.282745。DPO较batch1两个范围三项点值回升，但COMET和BLEU四个配对95%区间均跨零；回归chrF差+0.485918区间[0.088344,0.950199]，不是整体胜出。DPO回归对DeepSeek COMET差−0.010033区间[−0.017895,−0.002818]、BLEU差−1.356795区间跨零。两端点未过开发门槛，决定在新回归生成前冻结为空。challenge封存。\n\n1000条新全文生成及COMET、BLEU、chrF与完整配对重采样独立审计PASS。新SFT出现一条正常EOS的严重变量重复，贡献其回归COMET下降约87.65%；新DPO恢复一条技能图标，贡献相对batch1 DPO回归净增量约76.00%，但仍有英文技能名重复、另一技能组合图标丢失、雷击火焰信息遗漏及should损失。19条预登记示例实际阅读，未将助手判断当人工真值或总体错误率，全部负结果保留。\n\n累计Metal峰值39.850／47.196GB包含独立两损失長序列探针，首次正式更新前已达到，不冒充瞬时训练占用。更新计时185.40／375.13秒含目标诊断，不含启动探针和验证；新代码合并辅助前向，因此新旧耗时不单独归因于batch。两组44次更新仍全部触发clip。\n\n三套PNG/SVG和六张保存重载原生图实际查看。Excel新增5页6图、1000条译文及1088个空白人工格；原{book['old_cells_and_styles_preserved']}单元格/样式、172图及旧评价保留。备份原子提交后99页178图，SHA {book['sha256']}，独立XML、ZIP、哈希回读PASS。首次Excel构建默认Node4GB堆OOM，主表SHA未变；同构建器用进程级12GB堆上限完成，失败收据保留，科学结果未更改。\n\n下一方向：44对正例技能图标覆盖0条，先复核原训练区真实结构语料，再登记纯DPO与加入独立真实语料回放的DPO对照；区别于旧同chosen保持项。新回放包、系数和训练尚NOT RUN，不原样重跑已有负结果、不盲加轮。无API、下载、自动检测或发布。完整报告reports/coverage-accum-20261003；docs/28保留登记时事实，不修改冻结协议。\n'''
    with (ROOT/'docs/13-持续训练与筛选记录.md').open('a') as f:f.write(note)
    with (QUEUE/'README_ZH.md').open('a') as f:
        f.write(f'\n\n## 实际完成状态\n\n{utc()}：两组各44次更新、开发200与暴露回归300各两组全文生成/评分、独立审计、19条助手核对、曲线及Excel提交复核均完成。主表99页178图，SHA {book["sha256"]}。两端点未晋级；新回放方向仅PROPOSAL/NOT RUN。队列与子进程已退出，没有自动检测。见../coverage-accum-20261003/README_ZH.md。\n')
    with (ROOT/'reports/workbook-2026-09-22/README_ZH.md').open('a') as f:
        f.write(f'\n\n### 有效批次2留档（20261003版）\n\n当前99页178图；新增五个“有效批次”页，逐条L/M列供评价，训练数据J/K列供核对。原94页172图与全部人工评价保留。SHA256 {book["sha256"]}。独立检查见../coverage-accum-queue-20261003/workbook-postcommit-check.json。\n')
    with (ROOT/'reports/workbook-2026-09-22/README.md').open('a') as f:
        f.write(f'\n\n### Effective batch 2 archive (version 20261003)\n\nCurrent workbook: 99 sheets and 178 native charts. Five new effective-batch sheets preserve all prior 94 sheets, 172 charts, and manual notes. New translation review uses L/M and pair review uses J/K. SHA256 {book["sha256"]}. Independent readback: ../coverage-accum-queue-20261003/workbook-postcommit-check.json.\n')
    state=read(ROOT/'status.json');save(QUEUE/'status-before-completion.json',state,exclusive=True)
    state.update(stage='COVERAGE_ACCUM_COMPLETE_NO_CANDIDATE',active_run=None,active_runs=[],updated_utc=utc(),last_verified_utc=utc(),
        latest_complete_report=str(REPORT.relative_to(ROOT)),next_action='Training-pool structural coverage review then preregister DPO with independent real-data replay; proposal, not run.')
    state['coverage_accum'].update(status='COMPLETE_ARCHIVED_NO_DEV_CANDIDATE',queue_pid=None,child_pid=None,
        last_actual_check_utc=utc(),formal_training='BOTH_COMPLETE_44_UPDATES',independent_audit='PASS',
        raw_output_counts={p.name:len(p.read_text().splitlines()) for p in (ROOT/'runs/2026-10-03_coverage_accum_generation_01/outputs').glob('*.jsonl')},
        dev_result_status='FULL_INDEPENDENT_AUDIT_PASS',selected_endpoint=None,
        regression_metrics={k:{m:summary['splits']['regression300']['metrics'][m][k] for m in ['COMET','BLEU','chrF']} for k in ['batch1_sft','batch1_dpo','sft','dpo']},
        assistant_case_reviews=19,human_review='NOT_RUN',curves='SOURCE_AND_VISUAL_PASS',workbook='COMMITTED_AND_READBACK_PASS',
        new_training_after_this_experiment='NOT_RUN',goal_achieved=False)
    state['workbook_current'].update(path=book['path'],sha256=book['sha256'],sheets=99,charts=178,last_update_utc=utc(),verification='PASS')
    save(ROOT/'status.json',state)
    save(QUEUE/'state.json',{'utc':utc(),'stage':'ALL_COMPLETE_ARCHIVED_NO_DEV_CANDIDATE','queue_pid':None,'child_pid':None,
        'actual_queue_exit_verified':True,'new_branch':'PROPOSAL_NOT_RUN','automatic_monitoring':False})
    check_frozen()
    print({'status':'RESULTS_DOCS_STATUS_COMPLETE','workbook_sha256':book['sha256'],'next_direction':'PROPOSAL_NOT_RUN'})


if __name__ == '__main__':main()
