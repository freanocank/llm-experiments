from pathlib import Path
import json,hashlib,datetime,zipfile,re,xml.etree.ElementTree as ET
Q=Path(__file__).resolve().parent;ROOT=Q.parents[1]
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
r=read(Q/'workbook-update-receipt.json');v=read(Q/'workbook-preservation-check.json');visual=read(Q/'workbook-visual-check.json')
w=ROOT/'reports/workbook-2026-09-22/outputs/export-04/实验记录与译文评价.xlsx'
assert r['status']=='COMMITTED' and v['status']==visual['status']=='PASS'
assert sha(w)==r['current_sha256']==v['staged_sha256']==visual['staged_sha256'] and sha(r['backup'])==r['prior_sha256']
with zipfile.ZipFile(w) as z:
    assert z.testzip() is None
    ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    sheets=ET.fromstring(z.read('xl/workbook.xml')).findall(ns+'sheets/'+ns+'sheet')
    charts=[p for p in z.namelist() if re.search(r'/charts/chart\d+\.xml$',p)]
    assert len(sheets)==166 and len(charts)==246
for source in read(Q/'archive-data.json')['sources']+read(Q/'execution-freeze.json')['files']:
    assert sha(source['path'])==source['sha256']
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
out={'status':'PASS','utc':now,'main':str(w),'sha256':sha(w),'sheets':166,'native_charts':246,'backup':r['backup'],'backup_sha256':sha(r['backup']),
    'ZIP_CRC':'PASS','old_cells_and_styles_preserved':v['old_cells_and_styles_preserved'],'old_charts_preserved':244,
    'old_worksheet_drawing_parts_byte_preserved':v['old_worksheet_and_drawing_parts_byte_preserved'],'all_prior_manual_notes_preserved':True,
    'new_sheets':2,'new_charts':2,'diagnostic_rows':18,'full_cases':4,'new_manual_cells':44,'actual_visual_checks':13,'saved_reloaded_charts':2}
assert not(Q/'workbook-postcommit-check.json').exists();save(Q/'workbook-postcommit-check.json',out)
s=read(Q/'state.json');s.update(status='COMPLETE_AUDIT_INTERPRETATION_AND_EXCEL',archive=out,utc=now,pid=None,child_pid=None);save(Q/'state.json',s)
s=read(ROOT/'status.json');s.update(stage='UL_V9_AND_GRADIENT_DIAGNOSTIC_ARCHIVED',updated_utc=now,last_verified_utc=now,active_run=None,active_runs=[])
s['gradient_contribution'].update(status='COMPLETE_AUDIT_INTERPRETATION_AND_EXCEL',queue_pid=None,child_pid=None,completed_jobs=26,
    new_jobs=24,reused_jobs=2,actual_max_peak_GiB=28.77568820118904,archive=out)
s['workbook_current'].update(status='VERIFIED_AND_SAVED',sha256=sha(w),sheets=166,charts=246,last_update_utc=now,
    latest_append_receipt=str((Q/'workbook-postcommit-check.json').relative_to(ROOT)),latest_review_sheet='梯度贡献案例',
    latest_review_sheets=['梯度贡献结果','梯度贡献案例'],latest_review_input_columns={'梯度贡献结果':['N','O'],'梯度贡献案例':['J','K']},
    new_manual_input_cells=44)
s['last_workbook_receipt']=str((Q/'workbook-postcommit-check.json').relative_to(ROOT))
s['next_action']='Preregister source-bound token-prefix coverage audit using original4 masks and cached27 greedy; no automatic alpha/epoch increase.'
save(ROOT/'status.json',s)
with(ROOT/'docs/13-持续训练与筛选记录.md').open('a') as f:
    f.write(f'\n\n## {now} DPO/错词UL梯度贡献诊断已实际完成与留档\n\n26逻辑梯度组，24新算、2复用；全部12896梯度张量、全词表UL及同图18条logp（差0）CPU独立读回PASS。每个参数点前后摘要一致，0优化器更新、0新训练曝光、0生成/COMET/API。实际最高28.775688GiB，新算199.631秒；首版/v2的24GiB资源失败完整保留，v3另登记32GiB线，并未更改数值容差或追改失败。\n\n8单条和10批次全部实际解释：单条0.1UL/DPO范数比8.01%–27.17%，批次4.37%–24.11%；所有点积为正、余弦0.052–0.268；合成batch2偏转2.49°–13.02°。不支持简单“没有贡献”或“反向抵消”，也不能据此宣称真实Adam轨迹或质量改善。原8目标仍3保持5未解决。下一步优先核查训练负例与已存greedy的前缀覆盖，不自动提高alpha/轮数。\n\n2幅独立三面板图实际查看，主Excel新增2页2原生图、18诊断行、4完整原文/参考/负例及原ULgreedy和44人工空格。旧{v["old_cells_and_styles_preserved"]}单元格样式、244图、{v["old_worksheet_and_drawing_parts_byte_preserved"]}旧组件、全部人工评价保留；独立XML、13实际视觉含2重载图、备份原子提交及ZIP/哈希读回PASS。当前166页246图，SHA{sha(w)}，收据{(Q/"workbook-postcommit-check.json").relative_to(ROOT)}。\n')
print(json.dumps(out,ensure_ascii=False))
