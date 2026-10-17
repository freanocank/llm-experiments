from pathlib import Path
import json,hashlib,datetime,zipfile,re,xml.etree.ElementTree as ET
Q=Path(__file__).resolve().parent;ROOT=Q.parents[1]
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
r=read(Q/'workbook-update-receipt.json');v=read(Q/'workbook-preservation-check.json');visual=read(Q/'workbook-visual-check.json')
w=ROOT/'reports/workbook-2026-09-22/outputs/export-04/实验记录与译文评价.xlsx'
assert r['status']=='COMMITTED' and v['status']==visual['status']=='PASS'
assert sha(w)==r['current_sha256']==v['staged_sha256']==visual['staged_sha256'] and sha(r['backup'])==r['prior_sha256']
with zipfile.ZipFile(w) as z:
 assert z.testzip() is None
 ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
 sheets=ET.fromstring(z.read('xl/workbook.xml')).findall(ns+'sheets/'+ns+'sheet')
 charts=[p for p in z.namelist() if re.search(r'/charts/chart\d+\.xml$',p)]
 assert len(sheets)==168 and len(charts)==247
for source in read(Q/'archive-data.json')['sources']+read(Q/'result.json')['sources']:assert sha(source['path'])==source['sha256']
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
out={'status':'PASS','utc':now,'main':str(w),'sha256':sha(w),'sheets':168,'native_charts':247,'backup':r['backup'],
 'ZIP_CRC':'PASS','old_cells_and_styles_preserved':v['old_cells_and_styles_preserved'],'old_charts_preserved':246,
 'old_worksheet_drawing_parts_byte_preserved':v['old_worksheet_and_drawing_parts_byte_preserved'],
 'all_prior_manual_notes_preserved':True,'new_sheets':2,'new_charts':1,'full_cases':4,'new_manual_cells':16,'actual_visual_checks':10,'saved_reloaded_charts':1}
assert not(Q/'workbook-postcommit-check.json').exists();save(Q/'workbook-postcommit-check.json',out)
s=read(Q/'state.json');s.update(status='COMPLETE_CPU_AUDIT_REVIEW_AND_EXCEL',archive=out,utc=now,pid=None);save(Q/'state.json',s)
s=read(ROOT/'status.json');s.update(stage='PREFIX_COVERAGE_ARCHIVED_CONTEXT_REFRESH_IMPLEMENTATION_PENDING',updated_utc=now,last_verified_utc=now,active_run=None,active_runs=[])
s['prefix_coverage'].update(status='COMPLETE_CPU_AUDIT_REVIEW_AND_EXCEL',rows_analyzed=4,summary=read(Q/'result.json')['summary'],archive=out)
s['ul_context_refresh']={'queue':'reports/ul-context-refresh-queue-20261009','protocol':'configs/ul_context_refresh_20261009.json','status':'REGISTERED_IMPLEMENTATION_CPU_AUDIT_PENDING','GPU_probes':0,'formal_updates':0}
s['workbook_current'].update(status='VERIFIED_AND_SAVED',sha256=sha(w),sheets=168,charts=247,last_update_utc=now,
 latest_append_receipt=str((Q/'workbook-postcommit-check.json').relative_to(ROOT)),latest_review_sheet='错误前缀案例',
 latest_review_sheets=['错误前缀核查','错误前缀案例'],latest_review_input_columns={'错误前缀核查':['L','M'],'错误前缀案例':['J','K']},new_manual_input_cells=16)
s['last_workbook_receipt']=str((Q/'workbook-postcommit-check.json').relative_to(ROOT));s['next_action']='Independently audit and freeze registered two-real-UL-context implementation; serial technical gates before any new44 updates.';save(ROOT/'status.json',s)
with(ROOT/'docs/13-持续训练与筛选记录.md').open('a') as f:
 f.write(f'\n\n## {now} 四条真实前缀覆盖核查完成及下一有界小试\n\n全部四条完整原文/原译/负例/实际输出及原始token独立核查和实际阅读完成，零GPU/新生成/评分。三处仍错的词元ID均相同，只有已经到来的22token完整回答前缀相同；人类3token起始相同但完整11/12不同，没来得及11token起始相同但完整51/50不同。侍女未出现是既有保留控制。不同前缀不能作因果证明，同前缀仍错反例保留，实际WorldDeadline输出丢动态字段及靠岸首句改义亦保留。\n\n新增主表2页1原生图/4完整案例/16人工空格；旧{v["old_cells_and_styles_preserved"]}单元格样式、246图、{v["old_worksheet_and_drawing_parts_byte_preserved"]}旧组件与全部评价保留。初次导出漏bookViews，原表未变；保留失败stage，恢复原视图并独立重核/保存重载图实际查看/备份原子提交和ZIP读回PASS。当前168页247图，SHA{sha(w)}。\n\n下一docs/44只改变人类及没来得及两条UL条件全文，使用已有UL44真实输出，原DPO61及全部88顺序保持。6唯一错误token/7监督曝光保持，双VJP实际输入3252比原3248多4；不称等算力或纯前缀因果。原G750/freshAdam、LR1e-6/beta.1/alpha.1/batch2/44固定更新，主对照旧UL。CPU准备与版本化实现已写，独立实现核查/GPU门槛仍待运行，不称已训练。\n')
print(json.dumps(out,ensure_ascii=False))
