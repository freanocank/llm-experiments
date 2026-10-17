"""Archive the bounded LR comparison after computation and actual review."""
import ast
import csv
import hashlib
import subprocess
import zipfile
from error_coverage_low_lr_support_20261006 import *


def main():
    check_frozen();assert not (REPORT/'archive-readback.json').exists()
    cfg=read(PROTOCOL);summary=read(REPORT/'summary.json')
    audit=read(REPORT/'independent-audit.json');equivalent=read(REPORT/'high-low-equivalence-audit.json')
    book=read(QUEUE/'workbook-postcommit-check.json');review=read(REPORT/'review-conclusion.json')
    assert audit['status']==equivalent['status']==book['status']==read(REPORT/'figure-visual-check.json')['status']=='PASS'
    assert review['human_review']=='NOT_RUN' and review['all_selected_cases_full_read']
    assert sha(Path(book['path']))==book['sha256']
    actual=subprocess.run(['ps','-axo','pid,ppid,etime,command'],capture_output=True,text=True,check=True)
    active=[l for l in actual.stdout.splitlines() if any(x in l for x in ['run_error_coverage_low_lr_queue_20261006.py','run_error_coverage_low_lr_20261006.py','decode_error_coverage_low_lr_20261006.py'])]
    assert not active;save(QUEUE/'completion-process-check.json',{'status':'PASS','utc':utc(),'actual_ps_checked':True,'active_scientific_processes':active},exclusive=True)
    result=read(ROOT/cfg['arms']['dpo']['run']/'outputs/result.json')
    fit=read(ROOT/cfg['arms']['dpo']['run']/'outputs/training-pair-fit.json')
    lines=['# 同58对DPO低学习率对照','',
        '固定同58对真实语料、G750起点、顺序、7557chosen/7312rejected token、44次更新/88次曝光，只把学习率1e-6降至5e-7。高学习率500缓存与DeepSeek十轮复用。','',
        '| 范围 | 系统 | COMET | BLEU | chrF |','|---|---|---:|---:|---:|'];compact=[]
    for split,label in [('dev200','开发200'),('regression300','已暴露回归300')]:
        d=summary['splits'][split]
        for key,name in [('expanded58_dpo','58对LR1e-6'),('lower_lr58_dpo','58对LR5e-7')]:
            vals=[d['metrics'][m][key] for m in ['COMET','BLEU','chrF']]
            rendered=['整组暂缺' if v is None else f'{v:.6f}' for v in vals]
            compact.append([label,name,*vals]);lines.append('| '+label+' | '+name+' | '+' | '.join(rendered)+' |')
        vals=[d['comparisons'][m]['DeepSeek10_mean'] for m in ['COMET','BLEU','chrF']]
        compact.append([label,'DeepSeek十轮均值',*vals]);lines.append('| '+label+' | DeepSeek十轮均值 | '+' | '.join(f'{v:.6f}' for v in vals)+' |')
    lines+=['',review['quality_conclusion'],'','## 主要配对比较','']
    for split,label in [('dev200','开发200'),('regression300','已暴露回归300')]:
        for m in ['COMET','BLEU','chrF']:
            v=summary['splits'][split]['comparisons'][m]['pairs']['lower_lr58_dpo_minus_expanded58_dpo']
            lines.append(f'- {label}低率减高率的{m}差{v["delta"]}；95%描述区间{v["ci95"]}。')
    lines+=['',f'开发决定：{summary["dev_selection"]["decision"]}；固定44末步、22仅诊断，决定在新回归生成前冻结。回归不改选点，challenge100正文关闭。开发和回归已多次暴露，2000次分组配对区间不是新独立确认。','',
        '## 实际核验与样例','',
        f'全部{summary["full_new_outputs"]}条新译文与{summary["actual_new_COMET_scores"]}个全文COMET分数已独立检查。所有总体BLEU/chrF/COMET重算，全部报告区间从缓存重算，并独立交叉检查三个重采样抽签；不冒充独立复算所有2000抽签。旧缓存译文/分数原样保留，无截断、跳条或造分；父G750回归COMET历史整组暂缺仍保留。',
        '全部58数据、44组曝光、token预算、初始损失/样本/raw梯度范数与固定58reference常量精确相同；新14参考复算，整份reference JSON与高率组相同。四单条身份、三平均梯度、有限性、保存重载/重置/首步逐张量重放及原生全200验证通过。',
        f'实际完整阅读{review["rows_full_read"]}个事前规则选择样例与旧serve/out-of-sight反例，不是人工金标或总体错误率：{review["case_conclusion"]}',
        f'原生验证loss {result["initial_valid_loss"]:.9f}→{result["final_valid_loss"]:.9f}；训练偏好正margin {fit["positive_margins"]}/58，属于训练拟合，不替代泛化质量。更新含目标诊断{result["update_seconds"]:.2f}秒，累计Metal峰值{result["peak_metal_gb"]:.3f}GB含长探针；不是瞬时内存或独立算法效率因果结论。',
        '同4bit基座、全32层rank16/scale20、beta0.1、freshAdam，有效batch2未裁剪梯度平均后一次clip1。FP32/TF32=0训练，原生TF32=1验证/greedy/max512/prompt不变。现有数据和项目原译均可能含上下文/版本疑点，助手标注不是人工真值。',
        '首次CPU准备缺Path导入，在写冻结列表时失败、0GPU更新；保留全部已创建数据/协议/代码后独立补全冻结。首版未运行Excel标题继承44vs58说明，在副本v2更正为同58低率对照，科学数据与代码不改。','',
        '## 留档与后续方向','',
        f'主Excel{book["sheets"]}页/{book["charts"]}图、SHA {book["sha256"]}；旧{book["old_cells_and_styles_preserved"]}单元格/样式与190原生图及所有人工笔记保留。新增500全文、同数据复核和1116空人工格，L/M与J/K可填写；三套PNG/SVG和六个保存重载原生图实际查看。',
        review['next_direction'],
        '无新API、下载、付费服务、自动检测或材料发布。原始输出、失败、曲线、数据与哈希完整留档。','']
    (REPORT/'README_ZH.md').write_text('\n'.join(lines))
    (REPORT/'README.md').write_text('# Same58 preference pairs: half-LR DPO\n\nOriginalG750,44 updates/88 exposures, identical source/token/reference/order. LR1e-6 versus5e-7. All500 new complete translations/scores and budget equivalence independently audited. Repeatedly exposed development/regression, no independent challenge confirmation.\n\nSee README_ZH.md, summary.json, review-conclusion.json and independent-audit.json for observed results, adverse examples, limits and actual next direction. Existing workbook/manual notes preserved. No external API, downloads, publication or recurring monitoring.\n')
    with (REPORT/'简报_六行.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['范围','系统','COMET','BLEU','chrF']);w.writerows(compact)
    with (ROOT/'docs/13-持续训练与筛选记录.md').open('a') as f:
        f.write('\n\n## '+utc()+' 同58对低学习率完整结果与留档\n\n'+'\n'.join(lines[4:13])+'\n\n'+review['quality_conclusion']+'\n\n同58真实数据/order/token/reference/G750/44更新，只LR减半；实际500全文及分数独立审计/预算等价PASS。四单对/三平均梯度、重载重置首步复算与全200原生验证PASS。开发决定'+summary['dev_selection']['decision']+'先于回归生成，回归不重选，challenge封存。'+review['case_conclusion']+'\n\nExcel'+str(book['sheets'])+'页'+str(book['charts'])+'图、SHA'+book['sha256']+'，旧全部内容与人工笔记保留，三套图及六个保存重载原生图已实际查看。下一方向：'+review['next_direction']+'\n')
    for p in [QUEUE/'README_ZH.md',ROOT/'reports/workbook-2026-09-22/README_ZH.md']:
        with p.open('a') as f:f.write('\n'+utc()+f' 同58对低率DPO完成，主Excel{book["sheets"]}页{book["charts"]}图，新增500译文与1116人工空格，旧全部内容保留；详见reports/error-coverage-low-lr-20261006。\n')
    status=read(ROOT/'status.json');save(QUEUE/'status-before-completion.json',status,exclusive=True)
    status.update(stage='ERROR_COVERAGE_LOWER_LR_COMPLETE_ARCHIVED',active_run=None,active_runs=[],updated_date=utc()[:10],updated_utc=utc(),latest_complete_report=str(REPORT.relative_to(ROOT)))
    status['error_coverage_lower_lr'].update(status='COMPLETE_ARCHIVED',queue_pid=None,child_pid=None,training_steps=44,new_outputs=500,new_COMET_scores=summary['actual_new_COMET_scores'],scientific_audit='PASS',workbook='COMMITTED_READBACK_PASS',dev_candidate=summary['dev_selection']['provisional_candidate'],goal_achieved=False)
    status['workbook_current'].update(path=book['path'],sha256=book['sha256'],sheets=book['sheets'],charts=book['charts'],last_update_utc=utc(),verification='PASS');save(ROOT/'status.json',status)
    save(QUEUE/'state.json',{'utc':utc(),'stage':'ALL_COMPLETE_ARCHIVED','pid':None,'child_pid':None,'automatic_monitoring':False,'queue_exit_verified':True})
    check_frozen()
    files={PROTOCOL,ROOT/'docs/31-真实难例DPO低学习率对照.md',Path(__file__)}
    # These archive-only repairs and reviewers were added after the immutable
    # scientific freeze. Include the executed figure generator, not just the
    # original unexecuted plotting draft and its source hash.
    for name in ['plot_error_coverage_low_lr_v2_20261006.py',
                 'prepare_low_lr_memory_units_v2_20261006.py',
                 'repair_low_lr_workbook_title_v2_20261006.py',
                 'sources_error_coverage_low_lr_20261006.py',
                 'diagnose_low_lr_results_20261006.py',
                 'audit_low_lr_equivalence_20261006.py',
                 'prepare_low_lr_cases_20261006.py',
                 'prepare_error_coverage_low_lr_20261006.py',
                 'complete_error_coverage_low_lr_preparation_v2_20261006.py',
                 'readback_error_coverage_low_lr_workbook_20261006.py']:
        path=ROOT/'scripts'/name
        assert path.is_file(),name
        files.add(path)
    for folder in [REPORT,QUEUE,PACKAGE,ROOT/cfg['arms']['dpo']['run'],ROOT/cfg['generation_run']]:
        files.update(p for p in folder.rglob('*') if p.is_file() and p.suffix not in ['.zip','.safetensors'] and 'node_modules' not in p.parts and '__pycache__' not in p.parts and p.name!='queue.lock')
    for m in ['freeze.json','archive-method-freeze.json','supplemental-audit-review-freeze.json']:
        files.update(Path(x['path']) for x in read(QUEUE/m)['files'] if Path(x['path']).suffix=='.py')
    pending=[p for p in files if p.suffix=='.py'];parsed=set()
    while pending:
        p=pending.pop()
        if p in parsed:continue
        parsed.add(p)
        for node in ast.walk(ast.parse(p.read_text())):
            mods=([node.module] if isinstance(node,ast.ImportFrom) and node.module else [a.name for a in node.names] if isinstance(node,ast.Import) else [])
            for name in mods:
                h=ROOT/'scripts'/(name.split('.')[0]+'.py')
                if h.exists() and h not in files:files.add(h);pending.append(h)
    archive=REPORT/'真实难例DPO-低学习率对照-资料包-20261006.zip';manifest={str(p.relative_to(ROOT)):sha(p) for p in sorted(files)}
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(files):z.write(p,p.relative_to(ROOT))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and set(z.namelist())==set(manifest)
        assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in manifest.items())
    save(REPORT/'archive-readback.json',{'status':'PASS','utc':utc(),'archive':item(archive),'files':len(manifest),'files_sha256':manifest,'ZIP_CRC':'PASS','all_entry_hashes_verified':True,'excluded':'Adapter/Adam/model weights and main workbook remain at recorded paths with hashes; no publication.'},exclusive=True)
    print({'status':'COMPLETE_ARCHIVED','archive':item(archive),'workbook':book['sha256']})


if __name__=='__main__':main()
