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
STAGED = FOLDER / '.error-span-staging.xlsx'
REPORT = ROOT / 'reports/error-span-diagnostic-20261009'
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
    data=read(QUEUE/'archive-data.json');sheet='错误片段概率诊断'
    check(sha(QUEUE/'archive-data.json')==receipt['archive_data_sha256'],'Archive payload drift')
    for s in data['sources']:check(sha(Path(s['path']))==s['sha256'],'Source drift '+s['path'])
    check(read(REPORT/'independent-audit.json')['status']=='PASS_FULL48_REDUCTIONS_SOURCES_AND_BOUNDARIES','Scientific audit')
    raw=[json.loads(x) for x in (REPORT/'likelihoods.jsonl').read_text().splitlines()]
    idx={(r['model'],r['segment_id'],r['arm']):r for r in raw}
    plan=read(REPORT/'plan.json');check(len(idx)==48,'Full48 probability sequences')
    for row,(r,s) in enumerate(zip(data['rows'],plan['rows']),5):
        sid=s['segment_id']
        for i,v in enumerate(r,1):
            if i not in [7,11]:value(sheet,column(i)+str(row),v)
        for col,model,arm in [('D','G750','chosen'),('E','uniform61','chosen'),('F','priority61','chosen'),('H','G750','rejected'),('I','uniform61','rejected'),('J','priority61','rejected')]:
            value(sheet,col+str(row),idx[model,sid,arm]['span_mean_logp'])
        for col,a,b,arm in [('G','F','E','chosen'),('K','J','I','rejected')]:
            formula(sheet,col+str(row),f'{a}{row}-{b}{row}')
            value(sheet,col+str(row),idx['priority61',sid,arm]['span_mean_logp']-idx['uniform61',sid,arm]['span_mean_logp'])
        value(sheet,'P'+str(row),None);value(sheet,'Q'+str(row),None)
    for row,r in enumerate(data['detail'],25):
        for i,v in enumerate(r,1):value(sheet,column(i)+str(row),v)
    for row,r in enumerate(data['helper'],5):
        value(sheet,'S'+str(row),r[0])
        for i,f in enumerate(r[1:],20):
            formula(sheet,column(i)+str(row),f.lstrip('='))
            value(sheet,column(i)+str(row),new.value(sheet,f.lstrip('=')))
    for row,note in enumerate(data['notes'],16):value(sheet,'A'+str(row),note)
    check(new.tables['ErrorSpanNativeDiagnostic'].attrib['ref']=='A4:Q12','Full8 table')
    check(new.tables['ErrorSpanFullLikelihoods'].attrib['ref']=='A24:H48','Full24 reductions table')
    xml=new.sheets[sheet]['xml'];pane=xml.find('s:sheetViews/s:sheetView/s:pane',NS)
    check(pane is not None and pane.attrib.get('ySplit')=='4','Freeze header')
    dv=xml.find('s:dataValidations/s:dataValidation',NS)
    check(dv is not None and dv.attrib.get('sqref')=='P5:P12' and dv.findtext('s:formula1','',NS)=='"待复核,同意,不同意,需上下文"','Human dropdown')
    for address in [f'{c}{r}' for c in ['P','Q'] for r in range(5,13)]:value(sheet,address,None)
    components=[p for p in old.parts if p.startswith('xl/worksheets/') or p.startswith('xl/drawings/')]
    for p in components:check(p in new.parts and old.z.read(p)==new.z.read(p),'Old component changed '+p)
    cns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'};remaining=old_charts.copy();extra=[]
    for p in new.charts:
        h=hashlib.sha256(new.z.read(p)).hexdigest()
        if remaining[h]:remaining[h]-=1
        else:extra.append(p)
    expected=Counter([f"'错误片段概率诊断'!${c}$5:${c}${hi}" for c,hi in [('D',12),('E',12),('F',12),('T',11),('U',11)]])
    refs=[]
    for p in extra:
        x=ET.fromstring(new.z.read(p));check(x.find('.//c:barChart',cns) is not None,'Native column chart')
        sc=x.find('.//c:valAx/c:scaling',cns)
        minimum=float(sc.find('c:min',cns).attrib['val']);maximum=float(sc.find('c:max',cns).attrib['val'])
        check(minimum<=0<=maximum,'Column axis includes zero')
        for ser in x.findall('.//c:barChart/c:ser',cns):
            ref=ser.findtext('c:val/c:numRef/c:f','',cns);refs.append(ref)
            check(ser.findtext('c:cat/c:strRef/c:f','',cns) in ["'错误片段概率诊断'!$A$5:$A$12","'错误片段概率诊断'!$S$5:$S$11"],'Chart categories')
    check(Counter(refs)==expected,'Five series with actual source cells')
    saved=read(QUEUE/'workbook-saved-render-check.json');check(saved['staged_sha256']==sha(STAGED) and saved['charts_rendered']==2,'Actual saved charts missing')
    check(not [c.attrib['r'] for c in xml.findall('.//s:c',NS) if c.attrib.get('t')=='e'],'New formula error')
    result={'status':'FAIL' if errors else 'PASS','utc':datetime.now(timezone.utc).isoformat(),'source_sha256':sha(CURRENT),'staged_sha256':sha(STAGED),'old_cells_and_styles_preserved':preserved,'old_charts_preserved':len(old.charts),'old_components_byte_preserved':len(components),'sheets':len(new.sheets),'charts':len(new.charts),'new_charts':len(extra),'new_manual_cells':16,'full_training_examples_verified':8,'complete_sequence_reductions_verified':48,'native_chart_sources':refs,'errors':errors}
    (QUEUE/'workbook-preservation-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({**result,'errors':errors[:30]},ensure_ascii=False))
    if errors:raise SystemExit(1)

if __name__=='__main__':main()
