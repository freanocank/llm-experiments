"""Archive complete observed results, annotated examples, curves and preserved workbook."""
import csv
import ast
import subprocess
import zipfile
from independent_replay_support_20261004 import *

def main():
    check_frozen();cfg=read(PROTOCOL);summary=read(REPORT/'summary.json')
    audit=read(REPORT/'independent-audit.json');book=read(QUEUE/'workbook-postcommit-check.json')
    review=read(REPORT/'review-conclusion.json');figures=read(REPORT/'figure-source.json')
    assert audit['status']==book['status']=='PASS' and figures['visual_review']=='PASS'
    assert review['assistant_examples_reviewed']>0 and not review['human_gold']
    assert sha(Path(book['path']))==book['sha256']
    qpid=read(QUEUE/'state.json')['queue_pid']
    process=subprocess.run(['ps','-p',str(qpid),'-o','pid,ppid,etime,command'],capture_output=True,text=True)
    assert process.returncode==1,'Finite compute queue still running; do not claim finished'
    save(QUEUE/'completion-process-check.json',{'utc':utc(),'historical_queue_pid':qpid,'actual_ps_output':process.stdout,'ps_exit':process.returncode,'queue_exited':True},exclusive=True)
    train={a:read(ROOT/spec['run']/'outputs/result.json') for a,spec in cfg['arms'].items()}
    logs={a:read_jsonl(ROOT/spec['run']/'logs/train_steps.jsonl') for a,spec in cfg['arms'].items()}
    resource={'control':{k:train['control'][k] for k in ['update_seconds','peak_metal_gb','initial_valid_loss','final_valid_loss']},
        'mixed':{k:train['mixed'][k] for k in ['update_seconds','peak_metal_gb','initial_valid_loss','final_valid_loss']},
        'mixed_replay_to_DPO_raw_norm_ratio_mean':sum(r['replay']['replay_raw_gradient_norm']/r['replay']['dpo_raw_gradient_norm'] for r in logs['mixed'])/44,
        'mixed_component_cosine_mean':sum(r['replay']['component_gradient_cosine'] for r in logs['mixed'])/44,
        'clipped_updates':{a:sum(r['gradient_norm_before_clip']>1 for r in steps) for a,steps in logs.items()},
        'timing_caveat':'Includes objective diagnostics; mixed additionally logs component norms/cosine. Excludes startup/probes/native200 validations. Different execution conditions from earlier run; do not attribute time differences solely to objective.'}
    save(REPORT/'resource-summary.json',resource,exclusive=True)
    lines=['# 独立原译回放与DPO完整结果','',
        '固定原44对偏好、44次更新、原G750起点。纯DPO复算精确重现，混合条件额外44条不改写真实原译。回放lambda=1。本地试验和留档，不是公开发布。','',
        '| 范围 | 系统 | COMET | BLEU | chrF |','|---|---|---:|---:|---:|']
    compact=[]
    for split,label in [('dev200','开发200'),('regression300','已暴露回归300')]:
        d=summary['splits'][split]
        for key,name in [('batch2_dpo','纯DPO复算对照'),('mixed','DPO＋独立回放')]:
            values=[d['metrics'][m][key] for m in ['COMET','BLEU','chrF']]
            rendered=['暂缺' if v is None else f'{v:.6f}' for v in values]
            lines.append(f'| {label} | {name} | '+ ' | '.join(rendered)+' |')
            compact.append([label,name,*values])
        values=[d['comparisons'][m]['DeepSeek10_mean'] for m in ['COMET','BLEU','chrF']]
        lines.append(f'| {label} | DeepSeek十轮均值 | '+ ' | '.join(f'{v:.6f}' for v in values)+' |');compact.append([label,'DeepSeek十轮均值',*values])
    lines+=['','## 完整比较','']
    for split,label in [('dev200','开发200'),('regression300','已暴露回归300')]:
        d=summary['splits'][split]
        for right,name in [('batch2_dpo','纯DPO'),('DeepSeek10','DeepSeek十轮均值')]:
            for metric in ['COMET','BLEU','chrF']:
                v=d['comparisons'][metric]['pairs']['mixed_minus_'+right]
                lines.append(f'- {label}：回放减{name}的{metric}差{v["delta"]}，95%分组配对描述区间{v["ci95"]}。')
    lines+=['',f'开发决定：{summary["dev_selection"]["decision"]}；预先固定44步、22步仅诊断，开发决定早于新回归生成，未依回归更换终点。',
        '开发200和回归300均已多次探索，不能称新独立确认。分组重采样2000次，DeepSeek比较还包含十轮波动。challenge100未打开，未建立稳定全面超越DeepSeek的证据。','',
        '## 数据与方法','',
        '回放12图标、10其他结构、6长文、16普通文本，37组、1661监督token。与偏好44、开发200、已暴露回归300在ID、继承分组和规范化原文零重合；原SFT已见过，不是对父模型的新数据。原文/原译/提示不改，20条排除疑点保留完整来源；助手核对不当人工金标，快照修订一致性仍有限。全部12图标为单图标，不能证明多技能图标组合覆盖。',
        '目标为平均两个标准DPO损失加一条独立原译completion平均CE，lambda1预先固定。先累加未裁剪梯度，只做一次clip1再Adam。两组各6888原译和6678负例token，混合另1661回放token；44次更新，原44对两遍、回放44条一遍。新增数据和计算量，不能归因为单独一个算法机制。',
        '标准DPO：https://arxiv.org/abs/2305.18290；组合回放是本地改编，并非声明复现特定外部组合论文。',
        '全32层rank16、scale20、LR1e-6、beta0.1、新Adam、同原G750。训练FP32/TF32=0，验证与生成用原生精度/TF32=1；同prompt与解码。',
        f'纯DPO44步损失和梯度范数完全一致；22/44步496个adapter、994个Adam张量完全一致，完整验证值一致。旧500条译文/COMET复用是同一对照缓存，不是新增重复。混合新增500条全文及{summary["actual_new_COMET_scores"]}个新COMET分数完成独立核对，没有截断、跳条或补造分数。历史父模型回归COMET整组暂缺照旧保留。',
        '混合最短组件三图梯度和最长回放CE归一化梯度核对通过；长DPO身份核对通过，正式更新前丢弃技术更新、重置原G750、新Adam，首更新逐张量复现。最长三图联合探针未执行以保护48GB；不能把已执行的分项检查冒充完整长三图检查。','',
        '## 逐条观察与资源','',review['conclusion'],
        f'{review["assistant_examples_reviewed"]}个按登记规则选出的示例已实际读原文与各译文。包含高/低分差、全部原文图标条目、重复/空输出和固定随机样例，是说明性助手核对，不是总体错误率或人审结果。',
        f'资源与验证：{resource}。累计Metal峰值包括技术探针，不是瞬时训练占用。','',
        '## 留档与下一方向','',
        '完整分数summary.json、逐条comparison.json、原始输出、独立审计、review-conclusion.json、训练曲线PNG/SVG及来源哈希均保留。',
        f'Excel新增五个独立回放页、六个可编辑图，当前{book["sheets"]}页{book["charts"]}图。新逐条L/M及训练数据J/K评价栏留空，原{book["old_cells_and_styles_preserved"]}单元格/样式、178图和既有人工评价保留，SHA256 {book["sha256"]}。',
        '下一方向见next-direction-analysis.json；只有明确登记并实际启动才称新实验，未运行选项不能写成完成。无新API、下载、自动检测或外发。','']
    lines[-1:-1]=[
        '本轮额外完成训练侧覆盖排查：原6928条SFT只有28条单图标原文，零多图标原文；与本轮偏好、回放及评测隔离的剩余5072条仅6条单图标。未使用的隔离备用库1563条中有8条图标、2条多图标，后两条实际逐句核对：一条教程原译有明确重复语病而隔离，另一条四地形列表仅列为候选。两条不作为已形成训练集或偏好对。',
        '据此下一优先方向为真实训练侧结构、施事/受事与条件关系的错误覆盖；需拿到实际父模型负例并核对原译后才建新版本。本轮未选新权重、未启动下一组训练，不因一条干净候选声称已补足覆盖。'
    ]
    (REPORT/'README_ZH.md').write_text('\n'.join(lines))
    with (REPORT/'简报_六行.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['范围','系统','COMET','BLEU','chrF']);writer.writerows(compact)
    note=f'\n\n## {utc()} 独立原译回放与DPO完成\n\n'+ '\n'.join(lines[4:13])+f'\n\n两组各44更新；纯DPO完整精确复算，500旧输出缓存复用，混合条件500新全文与{summary["actual_new_COMET_scores"]}个新COMET分数独立审计PASS。开发决定{summary["dev_selection"]["decision"]}，未以暴露回归重选。44条原译回放lambda1，原训练池来源、偏好/评测隔离核查和排除理由已留档；并非新数据或人工金标。{review["conclusion"]}\n\n实际图表和逐条复核完成；主Excel{book["sheets"]}页{book["charts"]}图，SHA{book["sha256"]}，全部旧评价保留。技术短测/首更新重放/原生200重载核验完整；长三图联合检查未运行，没有夸大检查范围。资源计时及额外诊断开销单独记录。下一方向仅登记于报告next-direction-analysis.json的实际状态。见reports/independent-replay-20261004/README_ZH.md；docs/29保留训练前登记。无API、下载、自动检测、发布，challenge封存。\n'
    with (ROOT/'docs/13-持续训练与筛选记录.md').open('a') as f:f.write(note)
    for p in [QUEUE/'README_ZH.md',ROOT/'reports/workbook-2026-09-22/README_ZH.md']:
        with p.open('a') as f:f.write(f'\n{utc()} 独立回放完整计算、审计、图表和Excel留档完成。主表{book["sheets"]}页{book["charts"]}图，新增逐条L/M和数据J/K评价栏；全部旧内容保留。详细证据见reports/independent-replay-20261004。\n')
    with (ROOT/'reports/workbook-2026-09-22/README.md').open('a') as f:f.write(f'\nIndependent replay completed and audited: {book["sheets"]} sheets, {book["charts"]} charts, all previous cells and manual notes preserved. New translation review L/M and training review J/K.\n')
    status=read(ROOT/'status.json');save(QUEUE/'status-before-completion.json',status,exclusive=True)
    status.update(stage='INDEPENDENT_REPLAY_COMPLETE_ARCHIVED',active_run=None,active_runs=[],updated_utc=utc(),latest_complete_report=str(REPORT.relative_to(ROOT)))
    status['independent_replay'].update(status='COMPLETE_ARCHIVED',queue_pid=None,child_pid=None,training='44_UPDATES_BOTH',control_reproduction='EXACT',new_outputs=500,new_COMET_scores=summary['actual_new_COMET_scores'],scientific_audit='PASS',workbook='COMMITTED_READBACK_PASS',dev_candidate=summary['dev_selection']['provisional_candidate'],challenge_opened=False,goal_achieved=False)
    status['workbook_current'].update(path=book['path'],sha256=book['sha256'],sheets=book['sheets'],charts=book['charts'],last_update_utc=utc(),verification='PASS');save(ROOT/'status.json',status)
    save(QUEUE/'state.json',{'utc':utc(),'stage':'ALL_COMPLETE_ARCHIVED','queue_pid':None,'child_pid':None,'queue_exit_verified':True,'automatic_monitoring':False})
    check_frozen()
    archive=REPORT/'独立原译回放-DPO-实验资料包-20261004.zip'
    files=set([PROTOCOL,ROOT/'docs/29-独立原译回放与DPO试验.md'])
    for folder in [REPORT,QUEUE,ROOT/cfg['replay_package'],ROOT/cfg['arms']['control']['package'],ROOT/cfg['generation_run'],*[ROOT/x['run'] for x in cfg['arms'].values()]]:
        files.update(p for p in folder.rglob('*') if p.is_file() and p.suffix not in ['.zip','.safetensors'] and 'node_modules' not in p.parts and '__pycache__' not in p.parts and p.name!='queue.lock')
    files.update(ROOT/'scripts'/name for name in ['prepare_independent_replay_20261004.py','independent_replay_objective_20261004.py','independent_replay_support_20261004.py','independent_replay_native_valid_20261004.py','run_independent_replay_20261004.py','decode_independent_replay_20261004.py','analyze_independent_replay_20261004.py','audit_independent_replay_training_20261004.py','verify_independent_replay_20261004.py','run_independent_replay_queue_20261004.py','plot_independent_replay_20261004.py','prepare_independent_replay_cases_20261004.py','slices_independent_replay_20261004.py','contributions_independent_replay_20261004.py','sources_independent_replay_20261004.py','finalize_independent_replay_20261004.py'])
    # Preserve inherited local helpers too; model weights and installed runtimes
    # remain external as explicitly stated in the archive receipt.
    files.update(ROOT/'scripts'/name for name in ['inventory_structure_training_20261004.py','inventory_reserve_structure_20261004.py'])
    pending=[p for p in files if p.suffix=='.py'];parsed=set()
    while pending:
        source=pending.pop()
        if source in parsed:continue
        parsed.add(source)
        for node in ast.walk(ast.parse(source.read_text())):
            modules=([node.module] if isinstance(node,ast.ImportFrom) and node.module else
                     [x.name for x in node.names] if isinstance(node,ast.Import) else [])
            for name in modules:
                helper=ROOT/'scripts'/(name.split('.')[0]+'.py')
                if helper.exists() and helper not in files:files.add(helper);pending.append(helper)
    files.add(ROOT/'reports/independent-test300-queue-20260927/verify_workbook.py')
    manifest={str(p.relative_to(ROOT)):sha(p) for p in sorted(files)}
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(files):z.write(p,p.relative_to(ROOT))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and set(z.namelist())==set(manifest)
        import hashlib
        assert all(hashlib.sha256(z.read(name)).hexdigest()==digest for name,digest in manifest.items())
    save(REPORT/'archive-readback.json',{'status':'PASS','utc':utc(),'archive':item(archive),'files':len(manifest),'files_sha256':manifest,'ZIP_CRC':'PASS','all_entry_hashes_verified':True,
        'excluded_large_files':'Adapter/Adam and model weights remain at their recorded local paths with hashes. Main workbook is separately retained with backup and readback receipts.'},exclusive=True)
    print({'status':'COMPLETE_ARCHIVED','archive':item(archive),'workbook':book['sha256']})

if __name__=='__main__':main()
