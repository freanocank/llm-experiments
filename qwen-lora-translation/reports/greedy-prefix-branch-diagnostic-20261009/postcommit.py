from pathlib import Path
import json,hashlib,zipfile,xml.etree.ElementTree as ET,re
from datetime import datetime,timezone
Q=Path(__file__).resolve().parent;ROOT=Q.parents[1]
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
w=ROOT/'reports/workbook-2026-09-22/outputs/export-04/实验记录与译文评价.xlsx'
r=read(Q/'workbook-update-receipt.json');v=read(Q/'workbook-preservation-check.json');a=read(Q/'workbook-visual-check.json')
assert r['status']=='COMMITTED' and v['status']==a['status']=='PASS'
assert sha(w)==r['current_sha256']==v['staged_sha256']==a['staged_sha256'] and sha(r['backup'])==r['prior_sha256']
with zipfile.ZipFile(w) as z:
 assert z.testzip() is None
 ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
 sheets=ET.fromstring(z.read('xl/workbook.xml')).findall('s:sheets/s:sheet',ns)
 charts=[p for p in z.namelist() if re.search(r'/charts/chart\d+\.xml$',p)]
 assert len(sheets)==157 and len(charts)==237
 assert all(ET.fromstring(z.read(p)).tag=='{http://schemas.openxmlformats.org/drawingml/2006/chart}chartSpace' for p in charts)
 assert [s.attrib['name'] for s in sheets[-2:]]==r['new_sheets']
sources=read(Q/'archive-data.json')['sources']+read(Q/'plan.json')['inputs']+read(Q/'complete.json')['full_logit_files']+read(Q/'complete.json')['files']
for f in sources:assert sha(f['path'])==f['sha256'],f['path']
now=datetime.now(timezone.utc).isoformat()
out={'status':'PASS','utc':now,'main':str(w),'sha256':sha(w),'backup':r['backup'],'backup_sha256':sha(r['backup']),
     'sheets':157,'native_charts':237,'ZIP_CRC':'PASS','old_cells_styles_and_manual_notes_preserved':v['old_cells_and_styles_preserved'],
     'old_charts_preserved':235,'old_worksheet_drawing_components_including_directories':v['old_components_byte_preserved'],
     'new_sheets':2,'new_charts':2,'full_cases':8,'model_branch_pairs':32,'logical_scores':64,'distinct_inputs':56,'new_manual_cells':80,
     'actual_visual_views':len(a['actually_viewed']),'saved_reloaded_charts_actually_seen':2,'frozen_inputs_and_raw_full_vectors':'PASS','main_matches_independent_stage':True}
save(Q/'workbook-postcommit-check.json',out)
s=read(Q/'state.json');s.update(status='COMPLETE_COMPUTE_AUDIT_ALL8_REVIEW_AND_EXCEL',archive='COMMITTED_READBACK_PASS',updated_utc=now,pid=None,workbook_receipt=str((Q/'workbook-postcommit-check.json').relative_to(ROOT)));save(Q/'state.json',s)
s=read(ROOT/'status.json');s.update(stage='GREEDY_PREFIX_DIAGNOSTIC_ARCHIVED_NEXT_LOCAL_UNLIKELIHOOD_CPU',active_run=None,active_runs=[],updated_utc=now,last_verified_utc=now)
s['greedy_prefix_branch_diagnostic'].update(status='COMPLETE_COMPUTE_AUDIT_ALL8_REVIEW_AND_EXCEL',workbook_receipt=str((Q/'workbook-postcommit-check.json').relative_to(ROOT)),last_verified_utc=now)
s['workbook_current'].update(status='VERIFIED_AND_SAVED',sha256=sha(w),sheets=157,charts=237,last_update_utc=now,latest_append_receipt=str((Q/'workbook-postcommit-check.json').relative_to(ROOT)),latest_review_sheet='同前缀案例复核',latest_review_sheets=r['new_sheets'],latest_review_input_columns=['L/M','S/T'],new_manual_input_cells=80)
s['last_workbook_receipt']=str((Q/'workbook-postcommit-check.json').relative_to(ROOT))
s['next_error_token_ul']={'status':'CPU_TOKEN_MASK_SOURCE_AUDIT_PASS_RUNNER_NOT_IMPLEMENTED','protocol':'configs/error_token_ul_v2_20261009.json','protocol_sha256':sha(ROOT/'configs/error_token_ul_v2_20261009.json'),'queue':'reports/error-token-ul-v2-queue-20261009','PID':None,'GPU_runs':0,'formal_updates':0,'quality_outputs':0,'local_regions':4,'unique_local_tokens':6,'exposed_local_tokens':7,'cpu_audit':'reports/error-token-ul-v2-queue-20261009/cpu-independent-audit.json'}
assert read(ROOT/s['next_error_token_ul']['cpu_audit'])['status']=='PASS'
s['next_action']='Implement separately frozen four-error-token UL runner and numerical gates; same61 original pairs/order,G750/freshAdam. No new GPU or formal training started.';save(ROOT/'status.json',s)
with (ROOT/'docs/13-持续训练与筛选记录.md').open('a') as f:
 f.write('\n\n## '+now+' 实际greedy前缀诊断完成与下一小试\n\n56独立缓存回放、64逻辑分数、416全词表向量，92.35秒峰值4.135GiB。局部61全部652次原前缀argmax精确复现，32共同前缀向量同值，独立float64全向量重算最大差1.515e-6，零更新/新译文/COMET/API。8条全文逐项读完。句号对已经的差距普通61−0.5625、局部61−0.4375，但后者句号概率7.47%、排名5，实际已经11.57%、排名1，未修复。凡人案例比较的首token实际为“的人类”与“的”，3541排名不能称凡人语义排名；top3凡人直接接“他们与我”也不保证合语法。靠岸前缀实际止于甚至，token携带还；原协议的词级文字口径在解释中澄清，冻结映射不改。两同字控制不可区分，狼熊两表达都正确，不做8项胜率。\n\n主Excel备份/stage/独立XML/13实际视觉含2保存重载图/原子提交及ZIP哈希读回PASS：157页237原生图，SHA'+sha(w)+'。旧1528352单元格及样式、235图、620旧工作表绘图组件和所有人工评价保留。新增8完整案例、32模型分支对、64逻辑分数和80人工空格。诊断不提供新的翻译质量分数，未改变晋级决定。\n\n下一组docs/41已登记，主对照普通61：仍原61对/88顺序/G750+freshAdam/44固定更新，只有四处明确错误token增加alpha0.1的局部unlikelihood项。6唯一token、5条目曝光、7局部监督token，额外完整负例序列1629/实际输入1624，非等算力。动态性别不固定女性、凡人不缩人类、许可不变时间不足、完整动态句不追加已然谓语；模糊句式和漏译不粗罚。原译/原负例不改，不使用诊断拼接目标。首CPU版本配置字段缺失，0GPU并保留5份完整输入；v2绑定真实61 reference，完整61双侧分词/掩码/顺序/来源隔离独立CPU PASS。兼容runner、GPU探针及正式更新仍NOT RUN，不称正在训练。\n')
print(json.dumps(out,ensure_ascii=False))
