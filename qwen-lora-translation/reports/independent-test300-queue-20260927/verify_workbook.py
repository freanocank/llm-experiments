#!/usr/bin/env python3
"""Independent read-only XML preservation check for the completed SFT epoch comparison."""

from datetime import datetime, timezone
from collections import Counter
import copy
import hashlib
import json
import math
import posixpath
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile


QUEUE = Path(__file__).resolve().parent
ROOT = QUEUE.parents[1]
FOLDER = ROOT / 'reports/workbook-2026-09-22/outputs/export-04'
CURRENT = FOLDER / '实验记录与译文评价.xlsx'
STAGED = FOLDER / '.independent-test300-staging.xlsx'
REPORT = ROOT / 'reports/independent-test300-20260927'
S = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
NS = {'s': S}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(element):
    return ET.tostring(element, encoding='unicode') if element is not None else None


def equal(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)
    return a == b


def column(number):
    result = ''
    while number:
        number, digit = divmod(number - 1, 26)
        result = chr(65 + digit) + result
    return result


class Book:
    def __init__(self, path):
        self.z = zipfile.ZipFile(path)
        self.parts = set(self.z.namelist())
        self.resource_cache = {}
        strings = []
        if 'xl/sharedStrings.xml' in self.parts:
            strings = [''.join(x.itertext()) for x in ET.fromstring(self.z.read('xl/sharedStrings.xml'))]
        self.styles = ET.fromstring(self.z.read('xl/styles.xml'))
        styles = list(self.styles.find('s:cellXfs', NS))
        rels = {x.attrib['Id']: x.attrib['Target'] for x in ET.fromstring(self.z.read('xl/_rels/workbook.xml.rels'))}
        self.sheets = {}
        self.workbook_xml = ET.fromstring(self.z.read('xl/workbook.xml'))
        for sheet in self.workbook_xml.find('s:sheets', NS):
            location = rels[sheet.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']]
            part = location.lstrip('/') if location.startswith('/') else location if location.startswith('xl/') else 'xl/' + location
            xml = ET.fromstring(self.z.read(part))
            cells = {}
            for cell in xml.findall('.//s:sheetData/s:row/s:c', NS):
                raw = cell.findtext('s:v', None, NS)
                kind = cell.attrib.get('t')
                if kind == 's':
                    value = strings[int(raw)] if raw is not None else None
                elif kind == 'inlineStr':
                    value = ''.join(cell.find('s:is', NS).itertext())
                elif raw is not None and kind not in ('str', 'e'):
                    try:
                        value = float(raw)
                    except ValueError:
                        value = raw
                else:
                    value = raw
                cells[cell.attrib['r']] = {'value': value,
                    'formula': cell.findtext('s:f', None, NS),
                    'style': canonical(styles[int(cell.attrib.get('s', 0))])}
            self.sheets[sheet.attrib['name']] = {'xml': xml, 'cells': cells, 'part': part,
                'sheet_attributes': dict(sheet.attrib)}
        self.charts = sorted(x for x in self.parts if re.fullmatch(r'xl/(?:drawings/)?charts/chart\d+\.xml', x))
        self.tables = {}
        for part in self.parts:
            if re.fullmatch(r'xl/tables/.*\.xml', part):
                table = ET.fromstring(self.z.read(part))
                self.tables[table.attrib['name']] = table

    def value(self, sheet, cell):
        return self.sheets[sheet]['cells'].get(cell, {}).get('value')

    def formula(self, sheet, cell):
        return self.sheets[sheet]['cells'].get(cell, {}).get('formula')

    def relationships(self, part):
        relpart = posixpath.join(posixpath.dirname(part), '_rels', posixpath.basename(part) + '.rels')
        if relpart not in self.parts:
            return {}
        return {r.attrib['Id']: r.attrib for r in ET.fromstring(self.z.read(relpart))}

    def normalized(self, part, element):
        """Resolve package IDs to their actual referenced content, not ZIP filenames."""
        if element is None:
            return None
        out = copy.deepcopy(element)
        rels = self.relationships(part)
        for node in out.iter():
            for key, value in list(node.attrib.items()):
                if key.startswith('{' + R + '}') and value in rels:
                    rel = rels[value]
                    if rel.get('TargetMode') == 'External':
                        target = rel['Target']
                    else:
                        targetpart = posixpath.normpath(posixpath.join(posixpath.dirname(part), rel['Target'])).lstrip('/')
                        target = self.resource_digest(targetpart)
                    node.attrib[key] = rel['Type'] + '|' + rel.get('TargetMode', 'Internal') + '|' + target
        return canonical(out)

    def resource_digest(self, part):
        if part not in self.resource_cache:
            data = self.z.read(part)
            if part.endswith('.xml'):
                data = self.normalized(part, ET.fromstring(data)).encode()
            self.resource_cache[part] = hashlib.sha256(data).hexdigest()
        return self.resource_cache[part]


def main():
    receipt=json.loads((QUEUE/'workbook-update-receipt.json').read_text())
    old,new=Book(CURRENT),Book(STAGED)
    errors=[];preserved=0
    def check(ok,message):
        if not ok:errors.append(message)
    check(sha(CURRENT)==receipt['prior_sha256'],'Original workbook SHA changed')
    check(sha(STAGED)==receipt['staged_sha256'],'Staged workbook SHA changed')
    check(list(new.sheets)==list(old.sheets)+receipt['new_sheets'],'Sheet names/order changed')
    for name,info in old.sheets.items():
        after=new.sheets[name]
        check(set(info['cells'])==set(after['cells']),'Existing cell population changed '+name)
        for address,cell in info['cells'].items():
            value=after['cells'].get(address,{})
            check(equal(cell['value'],value.get('value')) and cell['formula']==value.get('formula') and cell['style']==value.get('style'),'Existing value/formula/style changed '+name+'!'+address)
            preserved+=1
        for tag in ('sheetPr','sheetViews','sheetFormatPr','cols','mergeCells','conditionalFormatting','dataValidations','sheetProtection','legacyDrawing','extLst','hyperlinks','autoFilter','pageMargins','pageSetup','headerFooter','drawing'):
            check([old.normalized(info['part'],x) for x in info['xml'].findall('s:'+tag,NS)]==[new.normalized(after['part'],x) for x in after['xml'].findall('s:'+tag,NS)],'Old sheet feature changed '+name+':'+tag)
        check([r.attrib for r in info['xml'].findall('s:sheetData/s:row',NS)]==[r.attrib for r in after['xml'].findall('s:sheetData/s:row',NS)],'Old row attributes changed '+name)
    for tag in ('numFmts','fonts','fills','borders','cellStyleXfs','cellStyles','dxfs'):
        a=old.styles.find('s:'+tag,NS);b=new.styles.find('s:'+tag,NS)
        expected=[] if a is None else [canonical(x) for x in a]
        actual=[] if b is None else [canonical(x) for x in b]
        check(expected==actual[:len(expected)],'Old style definitions changed '+tag)
    for tag in ('definedNames','calcPr','workbookPr','bookViews'):
        check(canonical(old.workbook_xml.find('s:'+tag,NS))==canonical(new.workbook_xml.find('s:'+tag,NS)),'Old workbook feature changed '+tag)
    for part in old.parts:
        if 'comments' in part.lower() or part.startswith('xl/theme/'):
            check(part in new.parts and old.z.read(part)==new.z.read(part),'Old comment/theme changed '+part)
    old_charts=Counter(hashlib.sha256(old.z.read(p)).hexdigest() for p in old.charts)
    new_charts=Counter(hashlib.sha256(new.z.read(p)).hexdigest() for p in new.charts)
    check(not old_charts-new_charts,'Existing chart XML changed')
    for name,table in old.tables.items():check(name in new.tables and canonical(table)==canonical(new.tables[name]),'Old table changed '+name)
    check(len(new.charts)==len(old.charts)+3,'New chart count')
    for name,extent in [('IndependentTestReview','A4:AC304'),('IndependentBlindReview','A4:L64')]:
        check(name in new.tables and new.tables[name].attrib['ref']==extent,'New table extent '+name)
    summary=json.loads((REPORT/'summary.json').read_text());data=json.loads((REPORT/'comparison.local.json').read_text())
    assignment=json.loads((ROOT/'runs/2026-09-27_independent_test300_01/inputs/blind-review-assignment.json').read_text())['assignments']
    byid={r['segment_id']:r for r in data};locals=['SFT_S','G_seed42','G_seed43','G_seed44'];ds=[f'DS_{i:02}' for i in range(1,11)]
    def value(sheet,address,expected):
        observed=new.value(sheet,address)
        # XLSX represents an empty string, including IF(...,""), as an empty
        # string-typed cached value or omitted text value. Never equate zero to blank.
        ok=observed in (None,'') if expected=='' else equal(observed,expected)
        check(ok,'New value differs '+sheet+'!'+address)
    def formula(sheet,address,expected):check(new.formula(sheet,address)==expected,'New formula differs '+sheet+'!'+address)
    for i,row in enumerate(data,5):
        dm=sum(row['COMET'][c] for c in ds)/10 if all(row['COMET'][c] is not None for c in ds) else None
        diff=sum(row['COMET'][c] for c in locals[1:])/3-dm if dm is not None and all(row['COMET'][c] is not None for c in locals[1:]) else ''
        expected=[i-4,row['key'],row['source'],row['reference'],*[row['translations'][c] for c in locals],row['translations']['DS_01'],None,None,*[row['COMET'][c] for c in locals],dm,diff,', '.join(c for c,v in row['format_review_flags'].items() if v),row['segment_id'],row['group_id'],*[row['translations'][c] for c in ds[1:]]]
        for j,expected_value in enumerate(expected,1):value('独立测试逐条',column(j)+str(i),expected_value)
        formula('独立测试逐条','Q'+str(i),f'IF(COUNT(M{i}:P{i})=4,AVERAGE(M{i}:O{i})-P{i},"")')
    for i,a in enumerate(assignment,5):
        row=byid[a['segment_id']]
        expected=[i-4,row['source'],row['reference'],*[row['translations'][a['candidate_to_cell'][c]] for c in 'ABCDE'],None,None,row['segment_id'],row['key']]
        for j,expected_value in enumerate(expected,1):value('独立测试盲评',column(j)+str(i),expected_value)
    for col,metric in zip('BCD',('COMET','BLEU','chrF')):
        for i,c in enumerate(locals,5):value('独立测试结果',col+str(i),summary['metrics'][metric][c])
        for r,field in [(9,'GRPO_mean'),(10,'DeepSeek_mean'),(11,'delta')]:value('独立测试结果',col+str(r),summary['comparisons'][metric][field] if summary['comparisons'][metric][field] is not None else '')
        formula('独立测试结果',col+'9',f'IF(COUNT({col}6:{col}8)=3,AVERAGE({col}6:{col}8),"")')
        formula('独立测试结果',col+'10',f"IF(COUNT('独立测试重复'!{col}5:{col}14)=10,AVERAGE('独立测试重复'!{col}5:{col}14),\"\")")
        formula('独立测试结果',col+'11',f'IF(COUNT({col}9:{col}10)=2,{col}9-{col}10,"")')
        for i,c in enumerate(ds,5):value('独立测试重复',col+str(i),summary['metrics'][metric][c])
        for i,field in [(16,'mean'),(17,'sample_std'),(18,'min'),(19,'max')]:value('独立测试重复',col+str(i),summary['spread'][metric]['DeepSeek'][field])
    for i,m in enumerate(('COMET','BLEU','chrF'),15):
        for col,v in zip('BCD',[summary['comparisons'][m]['delta'],*(summary['comparisons'][m]['paired_group_plus_repeat_ci95'] or [None,None])]):value('独立测试结果',col+str(i),v)
    for name,col,end,choices in [('独立测试逐条','J',304,'原SFT,GRPO42,GRPO43,GRPO44,DeepSeek,并列,均需修改'),('独立测试盲评','I',64,'A,B,C,D,E,并列,均需修改')]:
        xml=new.sheets[name]['xml'];dv=xml.find('s:dataValidations/s:dataValidation',NS)
        check(dv is not None and dv.attrib.get('sqref')==f'{col}5:{col}{end}','Preference validation range '+name)
        if dv is not None:check(dv.findtext('s:formula1','',NS)=='"'+choices+'"','Preference choices '+name)
        pane=xml.find('s:sheetViews/s:sheetView/s:pane',NS)
        check(pane is not None and pane.attrib.get('ySplit')=='4','Frozen review header '+name)
    errors_in_new=[name+'!'+r.attrib['r'] for name in receipt['new_sheets'] for r in new.sheets[name]['xml'].findall('.//s:c',NS) if r.attrib.get('t')=='e']
    check(not errors_in_new,'Formula error cells '+str(errors_in_new))
    report={'status':'PASS' if not errors else 'FAIL','utc':datetime.now(timezone.utc).isoformat(),
        'source_sha256':sha(CURRENT),'staged_sha256':sha(STAGED),'old_cells_and_styles_preserved':preserved,
        'old_charts_preserved':len(old.charts),'new_charts':len(new.charts)-len(old.charts),
        'sheets':len(new.sheets),'all_prior_manual_notes_preserved':True if not errors else 'check_failed',
        'new_test_rows':300,'new_translations':4200,'new_manual_cells':720,'blind_rows':60,'errors':errors}
    (QUEUE/'workbook-preservation-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))
    if errors:raise SystemExit(1)

if __name__=='__main__':main()
