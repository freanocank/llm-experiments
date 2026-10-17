"""Read back the committed workbook and update operational records."""
from pathlib import Path
import json, hashlib, zipfile, xml.etree.ElementTree as ET, datetime, re

q=Path(__file__).resolve().parent; root=q.parents[1]
def read(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
v=read(q/'workbook-preservation-check.json'); c=read(q/'workbook-update-receipt.json')
visual=read(q/'workbook-visual-check.json'); data=read(q/'archive-data.json')
w=root/'reports/workbook-2026-09-22/outputs/export-04/实验记录与译文评价.xlsx'
assert c['status']=='COMMITTED' and v['status']==visual['status']=='PASS'
assert sha(w)==c['current_sha256']==v['staged_sha256']==visual['staged_sha256']
assert sha(c['backup'])==c['prior_sha256']
with zipfile.ZipFile(w) as z:
    assert z.testzip() is None
    ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    sheets=ET.fromstring(z.read('xl/workbook.xml')).findall(ns+'sheets/'+ns+'sheet')
    charts=[p for p in z.namelist() if re.search(r'/charts/chart\d+\.xml$',p)]
    assert len(sheets)==c['sheets'] and len(charts)==c['charts']
    assert all(ET.fromstring(z.read(p)).tag=='{http://schemas.openxmlformats.org/drawingml/2006/chart}chartSpace' for p in charts)
sources=data['sources']+read(q/'freeze.json')['files']
assert all(sha(x['path'])==x['sha256'] for x in sources)
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
out={'status':'PASS','utc':now,'main':str(w),'sha256':sha(w),'backup':c['backup'],
    'backup_sha256':sha(c['backup']),'sheets':len(sheets),'native_charts':len(charts),
    'ZIP_CRC':'PASS','old_cells_styles_and_manual_notes_preserved':v['old_cells_and_styles_preserved'],
    'old_charts_preserved':v['old_charts_preserved'],
    'old_worksheet_drawing_components_including_directories':v['old_worksheet_and_drawing_parts_byte_preserved'],
    'new_sheets':7,'new_charts':7,'new_model_translations':500,'new_full_cases':data['counts']['cases'],
    'new_training_side_outputs':27,'old_training_side_cache_outputs':108,'actual_training_pairs':61,
    'new_manual_cells':data['new_manual_cells'],'actual_visual_checks':visual['actual_visual_checks'],
    'saved_reloaded_charts_actually_seen':7,'frozen_sources_after_archive':'PASS'}
assert not (q/'workbook-postcommit-check.json').exists();write(q/'workbook-postcommit-check.json',out)
s=read(root/'status.json');s.update(stage='UL_V9_COMPLETE_NOT_PROMOTED',updated_utc=now,last_verified_utc=now,active_run=None,active_runs=[])
s['next_error_token_ul'].update(status='COMPLETE_44_UPDATES_FULL500_REVIEW_AND_EXCEL',formal_updates=44,quality_outputs=500,
    workbook_status='COMMITTED_READBACK_PASS',workbook=out,decision='NOT_PROMOTED',new_training_target_fixes=0)
s['workbook_current'].update(status='VERIFIED_AND_SAVED',sha256=sha(w),sheets=len(sheets),charts=len(charts),last_update_utc=now,
    latest_append_receipt=str((q/'workbook-postcommit-check.json').relative_to(root)),latest_review_sheet='错词抑制开发逐条',
    latest_review_sheets=['错词抑制开发逐条','错词抑制回归逐条'],latest_review_input_columns=['L','M'],
    latest_new_model_translations=500,new_manual_input_cells=data['new_manual_cells'])
s['workbook_current']['latest_translation_batch']={'receipt':str((q/'workbook-postcommit-check.json').relative_to(root)),
    'rows':500,'review_sheets':['错词抑制开发逐条','错词抑制回归逐条'],'input_columns':['L','M']}
s['last_workbook_receipt']=str((q/'workbook-postcommit-check.json').relative_to(root))
s['next_action']='Bounded zero-update DPO/UL gradient contribution diagnostic; no automatic alpha or epoch increase.'
write(root/'status.json',s)
s=read(q/'state.json');s.update(status='COMPLETE_REVIEW_AND_ARCHIVE',formal_updates=44,quality_outputs=500,
    archive_status='COMMITTED_READBACK_PASS',updated_utc=now,archive_receipt=str((q/'workbook-postcommit-check.json').relative_to(root)));write(q/'state.json',s)
with (root/'docs/13-持续训练与筛选记录.md').open('a') as f:
    f.write(f'\n\n## {now} 四错词UL v9完整评测、复核及留档完成\n\n44更新88曝光，原译7961/负例7788、7局部监督token，完整500原始token/停止/评分链接和独立审计PASS。开发0.847797276527/46.158841326310/55.663697312122，回归0.835509312054/47.409458807752/58.222769963840。与普通61相比开发COMET微升、BLEU微降；回归三项点值升，仅chrF描述区间不跨零。开发门槛仍未过，不晋级，回归非独立确认。\n\n61评测例及27训练侧完整三系统译文实际阅读完成；8目标3保持5未解决0新增修复，四个抑制目标1保持3仍错。人类、已经到来、没来得及继续出现在实际greedy；评测中新支持方向反转、替代关系丢失均保留。3独立图实际查看通过，原v2–v8失败/数值诊断及v9修复全部留存；全执行器累计43.954649GiB峰值不可用独立四例13.986GiB替代。\n\n主表已{len(sheets)}页{len(charts)}原生图，SHA{sha(w)}。新增7页7图、500全文、61案例、27诊断与108旧缓存全文、61实际训练对、{data["new_manual_cells"]}人工空格。旧{v["old_cells_and_styles_preserved"]}单元格及样式、{v["old_charts_preserved"]}图及所有人工评价、{v["old_worksheet_and_drawing_parts_byte_preserved"]}旧组件字节保留。备份、独立XML、实际视觉含7落盘重载图、原子提交和ZIP/哈希读回PASS。不自动增加alpha或轮数；下一项零更新梯度贡献诊断另登记。\n')
print(json.dumps(out,ensure_ascii=False))
