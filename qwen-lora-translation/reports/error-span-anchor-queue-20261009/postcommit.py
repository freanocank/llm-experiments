from pathlib import Path
import json,hashlib,zipfile,xml.etree.ElementTree as ET,datetime,re
q=Path(__file__).resolve().parent;r=q.parents[1]
w=r/'reports/workbook-2026-09-22/outputs/export-04/实验记录与译文评价.xlsx'
v=json.loads((q/'workbook-preservation-check.json').read_text());c=json.loads((q/'workbook-update-receipt.json').read_text())
now=datetime.datetime.now(datetime.timezone.utc).isoformat();sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(w)==c['current_sha256']==v['staged_sha256'] and sha(c['backup'])==c['prior_sha256']
with zipfile.ZipFile(w) as z:
 assert z.testzip() is None
 sheets=ET.fromstring(z.read('xl/workbook.xml')).findall('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheets/{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheet')
 charts=[p for p in z.namelist() if re.search(r'/charts/chart\d+\.xml$',p)]
 assert len(sheets)==155 and len(charts)==235
 assert all(ET.fromstring(z.read(p)).tag=='{http://schemas.openxmlformats.org/drawingml/2006/chart}chartSpace' for p in charts)
sources=json.loads((q/'archive-data.json').read_text())['sources']+json.loads((q/'freeze.json').read_text())['files']
assert all(sha(x['path'])==x['sha256'] for x in sources)
out={'status':'PASS','utc':now,'main':str(w),'sha256':sha(w),'backup':c['backup'],'backup_sha256':sha(c['backup']),'sheets':155,'native_charts':235,'ZIP_CRC':'PASS','old_cells_styles_and_manual_notes_preserved':v['old_cells_and_styles_preserved'],'old_charts_preserved':228,'old_worksheet_drawing_components_including_directories':598,'new_sheets':7,'new_charts':7,'new_model_translations':500,'new_full_cases':57,'new_training_side_outputs':27,'old_training_side_cache_outputs':81,'actual_training_pairs':61,'new_manual_cells':1290,'actual_visual_checks':30,'saved_reloaded_charts_actually_seen':7,'frozen_sources_after_archive':'PASS','main_sha_matches_independent_stage_check':True,'readback_locator_fix':'First read-only check assumed xl/charts; actual artifact OOXML uses xl/drawings/charts. Readback v2 uses actual native chartSpace roots; no workbook modification.'}
(q/'workbook-postcommit-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False))
p=r/'status.json';s=json.loads(p.read_text());s.update(stage='SPAN_ANCHOR_COMPLETE_NOT_PROMOTED_NEXT_PREFIX_DIAGNOSTIC_PREPARATION',updated_utc=now,last_verified_utc=now,active_run=None,active_runs=[])
s['next_error_span_anchor'].update(status='COMPLETE_TRAINING_FULL500_REVIEW_AND_EXCEL',workbook_status='COMMITTED_READBACK_PASS',workbook=out)
s['workbook_current'].update(status='VERIFIED_AND_SAVED',sha256=sha(w),sheets=155,charts=235,last_update_utc=now,latest_append_receipt='reports/error-span-anchor-queue-20261009/workbook-postcommit-check.json',latest_review_sheet='局部约束开发逐条',latest_review_sheets=['局部约束开发逐条','局部约束回归逐条'],latest_review_input_columns=['L','M'],latest_new_model_translations=500,new_manual_input_cells=1290)
s['workbook_current']['latest_translation_batch']={'receipt':'reports/error-span-anchor-queue-20261009/workbook-postcommit-check.json','rows':500,'review_sheets':['局部约束开发逐条','局部约束回归逐条'],'input_columns':['L','M']}
s['last_workbook_receipt']='reports/error-span-anchor-queue-20261009/workbook-postcommit-check.json';s['next_action']='Preregister fixed8 common captured greedy-prefix zero-update likelihood diagnostic; no alpha/epoch increase.'
p.write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n')
p=q/'state.json';s=json.loads(p.read_text());s.update(status='COMPLETE_REVIEW_AND_ARCHIVE',archive_status='COMMITTED_READBACK_PASS',updated_utc=now,archive_receipt='reports/error-span-anchor-queue-20261009/workbook-postcommit-check.json');p.write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n')
with (r/'docs/13-持续训练与筛选记录.md').open('a') as f:f.write('\n\n## '+now+' 局部约束组留档完成\n\n主表已155页235原生图，SHA830e926892969c7bd09af212cdd0a9babfec0f5231de16969e7dcd3d9c5b8c62。新增7页7图/500全文/57案例/27诊断与81旧缓存/61实际训练对/1290人工空格。旧1514657单元格及样式、228图、全部人工评价与598旧工作表绘图组件（含目录）独立核验保留。30个实际视觉视图含7落盘重载图通过；初始裁剪未含合并标题和入选片段，补完整范围检查，未改科学数据。备份原子提交和ZIP CRC/哈希读回PASS。首读回按xl/charts查得0图，实际封装为xl/drawings/charts；保留失败记录后只修核查路径，所有235真实chartSpace已验证。全部冻结源再次核查。所有科学和工作簿进程已结束。本组不晋级，下一项共同实际greedy前缀零更新诊断尚待登记，非继续加权重。\n')
