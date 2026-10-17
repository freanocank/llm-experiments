#!/usr/bin/env python3
"""Read-only OOXML and source-data check of the staged replay workbook."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import xml.etree.ElementTree as ET

QUEUE = Path(__file__).resolve().parent
ROOT = QUEUE.parents[1]
FOLDER = ROOT / 'reports/workbook-2026-09-22/outputs/export-04'
CURRENT = FOLDER / '实验记录与译文评价.xlsx'
STAGED = FOLDER / '.greedy-prefix-staging.xlsx'
REPORT = ROOT / 'reports/greedy-prefix-branch-diagnostic-20261009'
spec = importlib.util.spec_from_file_location('old_readonly_xml', ROOT / 'reports/independent-test300-queue-20260927/verify_workbook.py')
shared = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)
Book, canonical, equal, column, NS = shared.Book, shared.canonical, shared.equal, shared.column, shared.NS

def read(path):
    return json.loads(path.read_text())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    receipt = read(QUEUE / 'workbook-update-receipt.json')
    old, new = Book(CURRENT), Book(STAGED)
    errors, preserved = [], 0
    def check(ok, message):
        if not ok:
            errors.append(message)
    def value(sheet, address, expected):
        observed = new.value(sheet, address)
        # An empty formula result may be represented by a missing text node.
        ok = observed in (None, '') if expected == '' else equal(observed, expected)
        check(ok, f'New value differs {sheet}!{address}: {observed!r} != {expected!r}')
    def formula(sheet, address, expected):
        check(new.formula(sheet, address) == expected, f'New formula differs {sheet}!{address}')

    check(receipt['status'] == 'STAGED', 'Receipt is not staged')
    check(sha(CURRENT) == receipt['prior_sha256'], 'Original workbook SHA changed')
    check(sha(STAGED) == receipt['staged_sha256'], 'Staged workbook SHA changed')
    check(list(new.sheets) == list(old.sheets) + receipt['new_sheets'], 'Sheet names/order changed')
    for name, info in old.sheets.items():
        after = new.sheets[name]
        check(set(info['cells']) == set(after['cells']), 'Existing cell population changed ' + name)
        for address, cell in info['cells'].items():
            observed = after['cells'].get(address, {})
            check(equal(cell['value'], observed.get('value')) and cell['formula'] == observed.get('formula') and cell['style'] == observed.get('style'), 'Existing value/formula/style changed ' + name + '!' + address)
            preserved += 1
        for tag in ('sheetPr', 'sheetViews', 'sheetFormatPr', 'cols', 'mergeCells', 'conditionalFormatting', 'dataValidations', 'sheetProtection', 'legacyDrawing', 'extLst', 'hyperlinks', 'autoFilter', 'pageMargins', 'pageSetup', 'headerFooter', 'drawing'):
            check([old.normalized(info['part'], x) for x in info['xml'].findall('s:' + tag, NS)] == [new.normalized(after['part'], x) for x in after['xml'].findall('s:' + tag, NS)], 'Old sheet feature changed ' + name + ':' + tag)
        check([r.attrib for r in info['xml'].findall('s:sheetData/s:row', NS)] == [r.attrib for r in after['xml'].findall('s:sheetData/s:row', NS)], 'Old row attributes changed ' + name)
    for tag in ('numFmts', 'fonts', 'fills', 'borders', 'cellStyleXfs', 'cellStyles', 'dxfs'):
        a, b = old.styles.find('s:' + tag, NS), new.styles.find('s:' + tag, NS)
        expected = [] if a is None else [canonical(x) for x in a]
        actual = [] if b is None else [canonical(x) for x in b]
        check(expected == actual[:len(expected)], 'Old style definitions changed ' + tag)
    for tag in ('definedNames', 'calcPr', 'workbookPr', 'bookViews'):
        check(canonical(old.workbook_xml.find('s:' + tag, NS)) == canonical(new.workbook_xml.find('s:' + tag, NS)), 'Old workbook feature changed ' + tag)
    for part in old.parts:
        if 'comments' in part.lower() or part.startswith('xl/theme/'):
            check(part in new.parts and old.z.read(part) == new.z.read(part), 'Old comment/theme changed ' + part)
    old_charts = Counter(hashlib.sha256(old.z.read(p)).hexdigest() for p in old.charts)
    new_charts = Counter(hashlib.sha256(new.z.read(p)).hexdigest() for p in new.charts)
    check(not old_charts - new_charts, 'Existing chart XML changed')
    check(len(new.charts) == len(old.charts) + 2, 'New chart count')
    for name, table in old.tables.items():
        check(name in new.tables and canonical(table) == canonical(new.tables[name]), 'Old table changed ' + name)
    import math
    data=read(QUEUE/'archive-data.json');summary=read(REPORT/'summary.json');review=read(REPORT/'semantic-review.json')
    check(sha(QUEUE/'archive-data.json')==receipt['archive_data_sha256'],'Payload drift')
    for s in data['sources']+read(REPORT/'plan.json')['inputs']:
        check(sha(Path(s['path']))==s['sha256'],'Source drift '+s['path'])
    audit=read(REPORT/'independent-audit.json')
    check(audit['status']=='PASS' and audit['prefix_mismatches']==0 and audit['distinct_inputs']==56,'Scientific audit')
    check(review['status']=='COMPLETE_ALL8_FULLTEXT_READ','Fulltext review')
    full='同前缀案例复核';detail='同前缀概率诊断'
    models=['G750','uniform61','priority61','span61']
    for row,(r,source) in enumerate(zip(data['case_rows'],summary['rows']),5):
        for i,v in enumerate(r,1):value(full,column(i)+str(row),v)
        for c,k in [('B','segment_id'),('C','source'),('D','project_target'),('E','full_deployed_translation'),('F','captured_prefix_text'),('G','deployed_branch'),('H','project_branch')]:
            value(full,c+str(row),source[k])
        value(full,'J'+str(row),review['rows'][row-5]['analysis'])
    for row,r in enumerate(data['detail_rows'],5):
        source=summary['rows'][(row-5)//4];m=models[(row-5)%4];z=source['models'][m];p=z['primary']
        for i,v in enumerate(r,1):
            if i!=7:value(detail,column(i)+str(row),v)
        for c,k in [('J','deployment_tokens'),('K','project_tokens'),('L','deployment_sum_logp'),('M','project_sum_logp'),('N','deployment_mean_logp'),('O','project_mean_logp')]:value(detail,c+str(row),z[k])
        value(detail,'Q'+str(row),source['segment_id'])
        if p is not None:
            for c,arm,k in [('C','deployment','text'),('D','project','text'),('E','deployment','logp'),('F','project','logp'),('H','deployment','rank'),('I','project','rank')]:value(detail,c+str(row),p[arm][k])
            formula(detail,'G'+str(row),f'F{row}-E{row}');value(detail,'G'+str(row),p['project']['logp']-p['deployment']['logp'])
        else:
            value(detail,'G'+str(row),None);check(not new.formula(detail,'G'+str(row)),'Identical must not get contrast')
    for row,r in enumerate(data['helper'],5):
        value(detail,'V'+str(row),r[0])
        for col,f in zip(['W','X','Y','Z'],r[1:]):
            formula(detail,col+str(row),f[1:]);value(detail,col+str(row),new.value(detail,f[1:]))
    for row,r in enumerate(data['period_helper'],31):
        value(detail,'V'+str(row),r[0])
        for col,f in zip(['W','X'],r[1:]):
            formula(detail,col+str(row),f[1:]);ref=f[5:-1];value(detail,col+str(row),math.exp(new.value(detail,ref)))
    for row,note in enumerate(data['notes'],39):value(detail,'A'+str(row),note)
    for sh,cols,hi,tablename,ref in [(full,['L','M'],12,'GreedyPrefixFullCases','A4:M12'),(detail,['S','T'],36,'GreedyPrefixFourModelScores','A4:T36')]:
        check(new.tables[tablename].attrib['ref']==ref,'Full flat table '+sh)
        xml=new.sheets[sh]['xml'];pane=xml.find('s:sheetViews/s:sheetView/s:pane',NS)
        check(pane is not None and pane.attrib.get('ySplit')=='4','Freeze header '+sh)
        dv=xml.find('s:dataValidations/s:dataValidation',NS)
        check(dv is not None and dv.attrib.get('sqref')==f'{cols[0]}5:{cols[0]}{hi}' and dv.findtext('s:formula1','',NS)=='"待复核,同意,不同意,需上下文"','Human dropdown '+sh)
        for c in cols:
            for row in range(5,hi+1):value(sh,c+str(row),None)
        check(not [c.attrib['r'] for c in xml.findall('.//s:c',NS) if c.attrib.get('t')=='e'],'New formula errors '+sh)
    components=[p for p in old.parts if p.startswith('xl/worksheets/') or p.startswith('xl/drawings/')]
    for p in components:check(p in new.parts and old.z.read(p)==new.z.read(p),'Old component changed '+p)
    cns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart','a':'http://schemas.openxmlformats.org/drawingml/2006/main'};remaining=old_charts.copy();extra=[];refs=[];actualcolors=[]
    for p in new.charts:
        h=hashlib.sha256(new.z.read(p)).hexdigest()
        if remaining[h]:remaining[h]-=1
        else:extra.append(p)
    expected=Counter([f"'同前缀概率诊断'!${c}$5:${c}$10" for c in ['W','X','Y','Z']]+[f"'同前缀概率诊断'!${c}$31:${c}$34" for c in ['W','X']])
    for p in extra:
        x=ET.fromstring(new.z.read(p));check(x.find('.//c:barChart',cns) is not None,'Native column chart')
        sc=x.find('.//c:valAx/c:scaling',cns);lo=float(sc.find('c:min',cns).attrib['val']);hi=float(sc.find('c:max',cns).attrib['val']);check((lo,hi) in [(-14,0),(0,.25)],'Expected zero-based bounds')
        for ser in x.findall('.//c:barChart/c:ser',cns):
            ref=ser.findtext('c:val/c:numRef/c:f','',cns);refs.append(ref)
            check(ser.findtext('c:cat/c:strRef/c:f','',cns) in ["'同前缀概率诊断'!$V$5:$V$10","'同前缀概率诊断'!$V$31:$V$34"],'Chart categories')
            colors=[n.attrib['val'].upper() for n in ser.findall('c:spPr/a:solidFill/a:srgbClr',cns)];actualcolors.extend(colors)
    check(Counter(refs)==expected,'Native six series source cells')
    check(Counter(actualcolors)==Counter(['788492','2D5278','B4872A','447866','B4872A','2D5278']),'Saved chart colors')
    saved=read(QUEUE/'workbook-saved-render-check.json');check(saved['staged_sha256']==sha(STAGED) and saved['charts_rendered']==2,'Saved actual chart rendering')
    result={'status':'FAIL' if errors else 'PASS','utc':datetime.now(timezone.utc).isoformat(),'source_sha256':sha(CURRENT),'staged_sha256':sha(STAGED),'old_cells_and_styles_preserved':preserved,'old_charts_preserved':len(old.charts),'old_components_byte_preserved':len(components),'sheets':len(new.sheets),'charts':len(new.charts),'new_charts':len(extra),'new_manual_cells':80,'full_cases':8,'model_branch_pairs':32,'logical_branch_scores':64,'distinct_sequences':56,'native_chart_sources':refs,'errors':errors}
    (QUEUE/'workbook-preservation-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({**result,'errors':errors[:30]},ensure_ascii=False))
    if errors:raise SystemExit(1)

if __name__=='__main__':main()
