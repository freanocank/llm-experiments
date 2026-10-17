"""Complete the audited58-pair run without altering frozen scientific outputs."""
import ast
import csv
import hashlib
import subprocess
import zipfile
from error_coverage_support_20261004 import *


def main():
    check_frozen()
    assert not (REPORT/'archive-readback.json').exists(), 'Already archived'
    cfg=read(PROTOCOL);summary=read(REPORT/'summary.json')
    audit=read(REPORT/'independent-audit.json');book=read(QUEUE/'workbook-postcommit-check.json')
    review=read(REPORT/'review-conclusion.json');visual=read(REPORT/'figure-visual-check.json')
    assert audit['status']==book['status']==visual['status']=='PASS'
    assert review['rows_full_read']==30 and review['human_review']=='NOT_RUN'
    assert sha(Path(book['path']))==book['sha256']
    processes=subprocess.run(['ps','-axo','pid,ppid,etime,command'],capture_output=True,text=True,check=True)
    active=[l for l in processes.stdout.splitlines() if any(x in l for x in ['run_error_coverage_20261004.py','run_error_coverage_queue_20261004.py','decode_error_coverage_20261004.py'])]
    assert not active, active
    save(QUEUE/'completion-process-check.json',{'utc':utc(),'status':'PASS','active_scientific_processes':active,'actual_ps_checked':True},exclusive=True)
    result=read(ROOT/cfg['arms']['dpo']['run']/'outputs/result.json')
    rows=[];lines=['# 真实难例覆盖DPO结果','',
        '本轮新增14个实际错误偏好对，总58对；原G750起点、有效批次2、44次Adam更新及88次样本曝光固定。与原44对对照比较，更新预算相同，但token、重复频率及负例采样政策不同。','',
        '| 范围 | 系统 | COMET | BLEU | chrF |','|---|---|---:|---:|---:|']
    for split,label in [('dev200','开发200'),('regression300','已暴露回归300')]:
        d=summary['splits'][split]
        for arm,name in [('batch2_dpo','旧44对DPO'),('expanded58_dpo','新增难例58对DPO')]:
            values=[d['metrics'][m][arm] for m in ['COMET','BLEU','chrF']]
            rows.append([label,name,*values]);lines.append('| '+label+' | '+name+' | '+' | '.join(f'{v:.6f}' for v in values)+' |')
        values=[d['comparisons'][m]['DeepSeek10_mean'] for m in ['COMET','BLEU','chrF']]
        rows.append([label,'DeepSeek十轮均值',*values]);lines.append('| '+label+' | DeepSeek十轮均值 | '+' | '.join(f'{v:.6f}' for v in values)+' |')
    lines+=['','开发COMET下降、BLEU/chrF小升，暴露回归基本持平；相对旧44对的全部六个主要差值95%描述区间均跨零，未证明整体优势。开发BLEU仍低于父模型，预登记决定NO_ENDPOINT_PASSES_DEV_GATE早于新回归生成；固定44步、22步仅诊断，不改选点。',
        '开发和回归已反复探索，区间是分组配对2000次重采样的描述性估计，不能当新独立确认。DeepSeek十轮缓存复用，无新增API；未实现稳定全面超越。challenge100正文未打开。','',
        '## 逐条观察','',
        '30条按事前规则选定的完整原文/原译/旧新输出/DeepSeek例子已实际阅读，属于助手分析，人工评价仍空，不统计总体错误率。',
        '`They will serve!` 新译为“他们愿意为所欲为”，较旧译更差，COMET却增加0.093682；这是指标漏检的真实反例，保留原始分数。`Out of my sight!` 新译补回“滚出我的视线”，是局部改善。',
        'InsultNoun被GetWomanMan替换、轮数3遗漏、两个技能图标丢失、self_replication链接被clone替换仍存在。近义改写和未经核实术语也造成大分差；不按分数上涨自动判定改善。','',
        '## 数据与核验','',
        '56条风险定向检索来源实际核对，30条原译有语义/遗漏/版本或上下文疑点隔离，26条原译原样保留。26×3本地采样78条全部EOS，14个不同词条出现可由原文确认的负例，其中8条长文、7条角色或条件问题；不用模型分数挑负例，不改写原文或参考译文。风险筛选30/56不是全库错误率，助手判断不是人工金标。部分错误只出现在temperature0.7采样，而greedy已正确，不能假定都代表部署常见错误。',
        '44个旧偏好对除coverage_origin从legacy27/new_reviewed归并为legacy44外，其余字段与token完全一致；原标签保存在legacy-origin-crosswalk.json。新增14用human_gold:false，与旧字段命名不同，独立审计v3按实际结构核验。两次审计工具失败及版本修复保留，未修改数据、评分、门槛或容差。',
        '数据ID、继承组和NFKC原文与开发200/回归300零重合，challenge只查身份元数据。实际训练7557chosen/7312rejected token、最长638完整token，无截断。旧44曝光66次、新14曝光22次，58条中30条两次/28条一次；旧44每条两次，非token与重复匹配。',
        '新14参考logp从相同可微DPO图缓存并丢弃梯度。四组单对梯度恒等式、三组两损失平均梯度、有限性、保存重载/重置与首更新逐张量重放均通过。完整500条新输出及全文COMET、BLEU、chrF和配对结果独立核验；包含全部总体指标重算和三个重采样抽签交叉检查，不夸大全部抽签独立复算。',
        f'原生200验证loss {result["initial_valid_loss"]:.9f}→{result["final_valid_loss"]:.9f}，58个训练偏好margin都正，不代表泛化更好。更新含目标诊断耗时{result["update_seconds"]:.2f}秒；累计Metal峰值{result["peak_metal_gb"]:.3f}GB包括长序列技术探针，不是瞬时训练占用。',
        'FP32训练/TF32=0，4bit基座未动；原生验证与greedy生成TF32=1，prompt/max512不变。beta0.1、rank16/全32层/scale20、freshAdam、LR1e-6、两条未裁剪梯度平均后一次clip1。','',
        '## 留档与下一假设','',
        f'主Excel已备份、分阶段构建、独立XML保留核验和实际图像检查，再原子提交：{book["sheets"]}页/{book["charts"]}原生图，SHA {book["sha256"]}。保留旧1427151单元格/样式、184图和全部人工笔记；新增500译文及1116空人工格，逐条L/M、数据J/K可填。三套PNG/SVG与保存重载六图已查看。',
        '下一假设仅把学习率1e-6降到5e-7，固定同58对、顺序、起点和44更新，以检验较小漂移能否减少退化；效果未预设。本报告完成时下一组尚未启动，需另行登记与实际技术核验。','']
    (REPORT/'README_ZH.md').write_text('\n'.join(lines))
    (REPORT/'README.md').write_text('# Real error coverage DPO\n\n58 unchanged real preference pairs,44 effective-batch2 updates from frozenG750. All500 full outputs/scores audited; no overall advantage demonstrated over the44-pair control. Both evaluation populations are repeatedly exposed; challenge stays sealed.\n\nSee README_ZH.md for metrics, caveats, actual case review and provenance. Assistant reviews are not human gold. Workbook109sheets/190charts, existing content preserved. Lower LR is a registered next hypothesis only at this completion boundary. No external API, download, publication or scheduled monitoring.\n')
    with (REPORT/'简报_六行.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['范围','系统','COMET','BLEU','chrF']);w.writerows(rows)
    with (ROOT/'docs/13-持续训练与筛选记录.md').open('a') as f:
        f.write('\n\n## '+utc()+' 真实难例覆盖58对完成与留档\n\n'+'\n'.join(lines[4:13])+'\n\n相对旧44对六项主要差区间均跨零，未过开发BLEU门槛，不晋级。44更新/88曝光，新增14实际负例与原44全保留；token及重复政策不同。500全文及评分独立审计PASS，四单对/三累积梯度与重载重放PASS。58训练margin全正、原生loss下降不替代质量。30个完整例子已读但非人工金标；serve误为为所欲为且COMET+0.093682，out of my sight局部恢复，其余变量/轮数/图标/链接问题保留。\n\n主Excel109页190图，全部旧内容/人工笔记保留，SHA'+book['sha256']+'；新增1116人工空格，三套图及六原生图实际查看。两次审计字段假设失败和绘图None失败均留档，科学产物未改。下一项拟同58数据/顺序/G750/44更新，仅降LR到5e-7，尚未训练。无API/下载/定时监测/发布，challenge封存。\n')
    for p in [QUEUE/'README_ZH.md',ROOT/'reports/workbook-2026-09-22/README_ZH.md']:
        with p.open('a') as f:f.write('\n'+utc()+' 真实难例覆盖完成：109页190图，旧内容与人工评价保留，新增500译文与1116评价格；详见reports/error-coverage-20261004。\n')
    status=read(ROOT/'status.json');save(QUEUE/'status-before-completion.json',status,exclusive=True)
    status.update(stage='ERROR_COVERAGE_COMPLETE_ARCHIVED',active_run=None,active_runs=[],updated_date=utc()[:10],updated_utc=utc(),latest_complete_report=str(REPORT.relative_to(ROOT)))
    status.setdefault('error_coverage',{}).update(status='COMPLETE_ARCHIVED',steps=44,new_outputs=500,new_COMET_scores=500,scientific_audit='PASS',workbook='COMMITTED_READBACK_PASS',goal_achieved=False,challenge_opened=False)
    status['workbook_current'].update(path=book['path'],sha256=book['sha256'],sheets=109,charts=190,last_update_utc=utc(),verification='PASS');save(ROOT/'status.json',status)
    save(QUEUE/'state.json',{'utc':utc(),'stage':'ALL_COMPLETE_ARCHIVED','pid':None,'child_pid':None,'automatic_monitoring':False,'queue_exit_verified':True})
    check_frozen()
    files={PROTOCOL,ROOT/'docs/30-真实难例覆盖与固定更新预算DPO.md',Path(__file__)}
    for folder in [REPORT,QUEUE,PACKAGE,ROOT/cfg['arms']['dpo']['run'],ROOT/cfg['generation_run'],
            *[ROOT/'reports'/x for x in ['training-error-mining-20261004','training-error-mining-round2-20261004','training-error-sampling-20261004']]]:
        files.update(p for p in folder.rglob('*') if p.is_file() and p.suffix not in ['.zip','.safetensors'] and 'node_modules' not in p.parts and '__pycache__' not in p.parts and p.name!='queue.lock')
    files.update(Path(x['path']) for x in read(QUEUE/'freeze.json')['files'] if Path(x['path']).suffix=='.py')
    files.update(ROOT/'scripts'/name for name in ['audit_error_coverage_training_v2_20261004.py','audit_error_coverage_training_v3_20261004.py','verify_error_coverage_v2_20261004.py','verify_error_coverage_v3_20261004.py','plot_error_coverage_v2_20261004.py','plot_error_coverage_v3_20261004.py','prepare_error_coverage_cases_20261004.py','review_error_coverage_cases_20261004.py'])
    files={p for p in files if p.exists()};pending=[p for p in files if p.suffix=='.py'];parsed=set()
    while pending:
        p=pending.pop()
        if p in parsed:continue
        parsed.add(p)
        for node in ast.walk(ast.parse(p.read_text())):
            mods=([node.module] if isinstance(node,ast.ImportFrom) and node.module else [a.name for a in node.names] if isinstance(node,ast.Import) else [])
            for mod in mods:
                h=ROOT/'scripts'/(mod.split('.')[0]+'.py')
                if h.exists() and h not in files:files.add(h);pending.append(h)
    archive=REPORT/'真实难例覆盖-DPO-实验资料包-20261006.zip'
    manifest={str(p.relative_to(ROOT)):sha(p) for p in sorted(files)}
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(files):z.write(p,p.relative_to(ROOT))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and set(z.namelist())==set(manifest)
        assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in manifest.items())
    save(REPORT/'archive-readback.json',{'status':'PASS','utc':utc(),'archive':item(archive),'files':len(manifest),'files_sha256':manifest,'ZIP_CRC':'PASS','all_entry_hashes_verified':True,'excluded':'Weights/Adam and main workbook remain at recorded local paths with SHA and backup/readback receipts.'},exclusive=True)
    print({'status':'COMPLETE_ARCHIVED','archive':item(archive),'workbook':book['sha256']})


if __name__=='__main__':main()
