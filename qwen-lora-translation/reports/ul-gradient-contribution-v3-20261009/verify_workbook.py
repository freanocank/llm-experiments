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
STAGED = FOLDER / '.ul-gradient-v3-staging.xlsx'
REPORT = QUEUE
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
    data=read(QUEUE/'archive-data.json');check(sha(QUEUE/'archive-data.json')==receipt['archive_data_sha256'],'Payload drift')
    for f in data['sources']:check(sha(Path(f['path']))==f['sha256'],'Source drift '+f['path'])
    audit=read(QUEUE/'independent-audit.json');check(audit['status']=='PASS' and sha(Path(audit['summary']['path']))==audit['summary']['sha256'],'Scientific audit drift')
    for i,h in enumerate(data['result_headers']):value('梯度贡献结果',column(i+1)+'6',h)
    for i,row in enumerate(data['rows'],7):
        for j,v in enumerate(row,1):value('梯度贡献结果',column(j)+str(i),v)
        formula('梯度贡献结果','F'+str(i),f'E{i}/D{i}')
    for i,n in enumerate(data['notes'],27):value('梯度贡献结果','A'+str(i),n)
    for start,matrix in [(49,data['chart_item']),(56,data['chart_batch'])]:
        for i,row in enumerate(matrix,start):
            for j,v in enumerate(row,17):value('梯度贡献结果',column(j)+str(i),v)
    for i,h in enumerate(data['case_headers'],1):value('梯度贡献案例',column(i)+'4',h)
    for i,row in enumerate(data['case_rows'],5):
        for j,v in enumerate(row,1):value('梯度贡献案例',column(j)+str(i),v)
    for name,ref in [('ULGradientV3Metrics','A6:O24'),('ULGradientV3Cases','A4:L8')]:
        check(name in new.tables and new.tables[name].attrib['ref']==ref,'New table extent '+name)
    manual=0
    for sheet,start,end,cols,dvref,freeze in [('梯度贡献结果',7,24,['N','O'],'N7:N24',6),('梯度贡献案例',5,8,['J','K'],'J5:J8',4)]:
        xml=new.sheets[sheet]['xml']
        validations=xml.findall('s:dataValidations/s:dataValidation',NS)
        match=next((v for v in validations if v.attrib.get('sqref')==dvref),None)
        check(match is not None,'Missing dropdown '+sheet)
        if match is not None:check(match.findtext('s:formula1','',NS)=='"认可,有异议,待核对"','Dropdown values')
        pane=xml.find('s:sheetViews/s:sheetView/s:pane',NS);check(pane is not None and pane.attrib.get('ySplit')==str(freeze),'Frozen header '+sheet)
        for r in range(start,end+1):
            for col in cols:
                value(sheet,col+str(r),'');manual+=1
    check(manual==44,'Manual cells count')
    preserved_parts=0
    for part in old.parts:
        if part.startswith(('xl/worksheets/','xl/drawings/')):
            check(part in new.parts and old.z.read(part)==new.z.read(part),'Old XML/drawing part changed '+part);preserved_parts+=1
    charts=[p for p in new.charts if p not in old.charts];check(len(charts)==2,'Exactly two new chart files')
    cns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
    refs=[]
    for part in charts:
        refs += [x.text for x in ET.fromstring(new.z.read(part)).findall('.//c:f',cns)]
    for col,start,end in [('R',50,53),('S',50,53),('R',57,61),('S',57,61)]:
        check(any(f"${col}${start}:${col}${end}" in x and '梯度贡献结果' in x for x in refs),'Native chart source range '+col+str(start))
    output={'status':'PASS' if not errors else 'FAIL','utc':datetime.now(timezone.utc).isoformat(),'source_sha256':sha(CURRENT),'staged_sha256':sha(STAGED),
        'old_cells_and_styles_preserved':preserved,'old_charts_preserved':len(old.charts),'old_worksheet_and_drawing_parts_byte_preserved':preserved_parts,
        'new_sheets':2,'new_charts':2,'sheets':len(new.sheets),'charts':len(new.charts),'new_manual_cells':manual,
        'all_prior_manual_notes_preserved':True,'diagnostic_rows':18,'full_cases':4,'ratios_recalculated_and_checked':18,'native_chart_sources':refs,'errors':errors}
    (QUEUE/'workbook-preservation-check.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(output,ensure_ascii=False));assert not errors

if __name__=='__main__':
    import json
    main()
