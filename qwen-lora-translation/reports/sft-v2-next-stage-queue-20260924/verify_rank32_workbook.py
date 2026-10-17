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
STAGED = FOLDER / '.rank32-completion-staging.xlsx'
REPORT = ROOT / 'reports/sft-v2-rank32-20260924'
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


receipt = json.loads((QUEUE/'rank32-workbook-update-receipt.json').read_text())
old, new = Book(CURRENT), Book(STAGED)
rows = json.loads((REPORT/'comparison.local.json').read_text())
summary = json.loads((REPORT/'summary.json').read_text())
errors = []
counts = {'preserved_old_cells':0,'preserved_styles':0,'preserved_manual_notes':0,
          'appended_translations':0,'new_review_rows':0,'old_charts':len(old.charts),'new_charts':len(new.charts)}
expected_new = ['v2容量对照','rank32训练记录','v2容量逐条']
if list(new.sheets) != list(old.sheets)+expected_new:
    errors.append('Worksheet names/order differ')
if len(old.sheets)!=46 or len(new.sheets)!=49 or len(old.charts)!=106 or len(new.charts)!=115:
    errors.append('Sheet/chart count differs')
for name, info in old.sheets.items():
    for ref, before in info['cells'].items():
        after = new.sheets[name]['cells'].get(ref)
        if after is None or not equal(before['value'], after['value']) or before['formula'] != after['formula']:
            errors.append(f'Old value/formula changed {name}!{ref}')
        else:
            counts['preserved_old_cells'] += 1
        if after is None or before['style'] != after['style']:
            errors.append(f'Old style changed {name}!{ref}')
        else:
            counts['preserved_styles'] += 1
    if {k:v for k,v in info['sheet_attributes'].items() if k != '{' + R + '}id'} != {
            k:v for k,v in new.sheets[name]['sheet_attributes'].items() if k != '{' + R + '}id'}:
        errors.append(f'Old worksheet attributes changed {name}')
    for tag in ('sheetPr', 'sheetViews', 'sheetFormatPr', 'mergeCells', 'conditionalFormatting',
                'dataValidations', 'sheetProtection', 'legacyDrawing', 'extLst', 'hyperlinks',
                'autoFilter', 'pageMargins', 'pageSetup', 'headerFooter', 'drawing'):
        if [old.normalized(info['part'], x) for x in info['xml'].findall('s:' + tag, NS)] != [
                new.normalized(new.sheets[name]['part'], x) for x in new.sheets[name]['xml'].findall('s:' + tag, NS)]:
            errors.append(f'Old sheet feature changed {name}:{tag}')
    old_rows = {r.attrib['r']: dict(r.attrib) for r in info['xml'].findall('s:sheetData/s:row', NS)}
    new_rows = {r.attrib['r']: dict(r.attrib) for r in new.sheets[name]['xml'].findall('s:sheetData/s:row', NS)}
    for number, attrs in old_rows.items():
        after = new_rows.get(number, {})
        if name == '逐条对照' and 5 <= int(number) <= 204:
            if float(after.get('ht', 0)) < float(attrs.get('ht', 0)):
                errors.append(f'Reviewer row height shrank {number}')
            attrs = {k:v for k,v in attrs.items() if k not in {'ht', 'customHeight', 'spans'}}
            after = {k:v for k,v in after.items() if k not in {'ht', 'customHeight', 'spans'}}
        elif name == '逐条对照':
            attrs = {k:v for k,v in attrs.items() if k != 'spans'}
            after = {k:v for k,v in after.items() if k != 'spans'}
        if attrs != after:
            errors.append(f'Old row attributes changed {name}:{number}')
    if name != '逐条对照' and canonical(info['xml'].find('s:cols', NS)) != canonical(new.sheets[name]['xml'].find('s:cols', NS)):
        errors.append(f'Old column attributes changed {name}')
for tag in ('numFmts', 'fonts', 'fills', 'borders', 'cellStyleXfs', 'cellStyles', 'dxfs'):
    before = old.styles.find('s:' + tag, NS)
    after = new.styles.find('s:' + tag, NS)
    expected = [] if before is None else [canonical(x) for x in before]
    actual = [] if after is None else [canonical(x) for x in after]
    if expected != actual[:len(expected)]:
        errors.append('Old style definitions changed ' + tag)
for tag in ('definedNames', 'calcPr', 'workbookPr', 'bookViews'):
    if canonical(old.workbook_xml.find('s:' + tag, NS)) != canonical(new.workbook_xml.find('s:' + tag, NS)):
        errors.append('Old workbook feature changed ' + tag)
for part in old.z.namelist():
    if 'comments' in part.lower() and (part not in new.parts or old.z.read(part) != new.z.read(part)):
        errors.append('Existing comments changed ' + part)
    if part.startswith('xl/theme/'):
        if part not in new.parts or old.z.read(part) != new.z.read(part):
            errors.append('Existing theme changed ' + part)
old_chart_bytes = Counter(hashlib.sha256(old.z.read(p)).hexdigest() for p in old.charts)
new_chart_bytes = Counter(hashlib.sha256(new.z.read(p)).hexdigest() for p in new.charts)
missing_charts = old_chart_bytes - new_chart_bytes
if missing_charts:
    errors.append('Existing chart definitions changed: ' + str(dict(missing_charts)))
counts['preserved_chart_definitions'] = sum(old_chart_bytes.values()) - sum(missing_charts.values())
for name in old.tables.keys() - {'TranslationReview'}:
    if name not in new.tables or canonical(old.tables[name]) != canonical(new.tables[name]):
        errors.append('Existing table changed ' + name)
if new.tables['TranslationReview'].attrib.get('ref') != 'A4:BB204':
    errors.append('Review table extent differs')
for name, extent in [('V2CapacityTranslationReview','A4:P204'),('V2Rank32TrainingSteps','A5:I6933')]:
    if name not in new.tables or new.tables[name].attrib.get('ref') != extent:
        errors.append('New table extent differs: '+name)
if canonical(old.tables['TranslationReview'].find('s:tableStyleInfo',NS)) != canonical(new.tables['TranslationReview'].find('s:tableStyleInfo',NS)):
    errors.append('Reviewer table style changed')
old_columns=[canonical(x) for x in old.tables['TranslationReview'].find('s:tableColumns',NS)]
new_columns=[canonical(x) for x in new.tables['TranslationReview'].find('s:tableColumns',NS)]
if new_columns[:len(old_columns)]!=old_columns:
    errors.append('Existing reviewer columns changed')

def check(condition, message):
    if not condition:
        errors.append(message)


def check_value(sheet, cell, expected):
    check(equal(new.value(sheet, cell), expected), 'Cell differs ' + sheet + '!' + cell)


def check_formula(sheet, cell, expected):
    check(new.formula(sheet, cell) == expected, 'Formula differs ' + sheet + '!' + cell)


def col_attributes(book, name, number):
    for entry in book.sheets[name]['xml'].findall('s:cols/s:col', NS):
        if int(entry.attrib['min']) <= number <= int(entry.attrib['max']):
            return {k:v for k,v in entry.attrib.items() if k not in {'min','max'}}
    return {}


for n in range(1,54):
    check(col_attributes(old,'逐条对照',n)==col_attributes(new,'逐条对照',n),
          'Old review column attributes changed '+column(n))
check(set(new.tables)==set(old.tables)|{'V2Rank32TrainingSteps','V2CapacityTranslationReview'},'Table identities differ')
check(len(rows)==200 and len({r['segment_id'] for r in rows})==200,'Source population differs')
arm='expanded_depth32_lore_ui_rank32'
control='expanded_depth32_lore_ui_rank16'
by_id={r['segment_id']:r for r in rows}
parent=json.loads((ROOT/'reports/sft-v2-rank16-resumed-20260924/comparison.local.json').read_text())
parent_by_id={r['segment_id']:r for r in parent}
for rownum in range(5,205):
    sid=old.value('逐条对照',f'K{rownum}')
    item=by_id[sid]
    check_value('逐条对照',f'BB{rownum}',item[arm])
    counts['appended_translations']+=1
for sheet,cols,end,counter in [('逐条对照','J',205,'preserved_manual_notes'),
    ('共享资料逐条','LM',405,'shared_assets_manual_cells_preserved'),
    ('v2秩逐条','GH',205,'rank16_manual_cells_preserved'),
    ('v2轮数逐条','HI',205,'epochs_manual_cells_preserved')]:
    counts[counter]=0
    for rownum in range(5,end):
        for col in cols:
            check(old.value(sheet,f'{col}{rownum}')==new.value(sheet,f'{col}{rownum}'),f'Manual evaluation changed {sheet}!{col}{rownum}')
            counts[counter]+=1
for i,item in enumerate(rows):
    rownum=i+5; p=parent_by_id[item['segment_id']]
    expected=[i+1,item['key'],item['source'],item['reference'],p[control],item[arm],item['deepseek'],None,None,
              p[control+'_COMET'],item[arm+'_COMET'],item['deepseek_COMET'],
              item[arm+'_COMET']-p[control+'_COMET'],item[arm+'_COMET']-item['deepseek_COMET'],item['segment_id'],item['group_id']]
    for n,value in enumerate(expected,1):check_value('v2容量逐条',f'{column(n)}{rownum}',value)
    check_formula('v2容量逐条',f'M{rownum}',f'K{rownum}-J{rownum}')
    check_formula('v2容量逐条',f'N{rownum}',f'K{rownum}-L{rownum}')
    counts['new_review_rows']+=1
dv=new.sheets['v2容量逐条']['xml'].find('s:dataValidations/s:dataValidation',NS)
check(dv is not None and dv.attrib.get('sqref')=='H5:H204','Reviewer dropdown differs')
if dv is not None:check(dv.findtext('s:formula1','',NS)=='"rank16,rank32,DeepSeek,并列,均需修改"','Reviewer choices differ')
for name,frozen in [('v2容量逐条','4'),('rank32训练记录','5')]:
    pane=new.sheets[name]['xml'].find('s:sheetViews/s:sheetView/s:pane',NS)
    check(pane is not None and pane.attrib.get('ySplit')==frozen,'Frozen header differs '+name)
paired=json.loads((ROOT/'reports/sft-v2-rank32-vs-rank16-20260924/summary.json').read_text())
result=summary['results'][arm]
control_result=json.loads((ROOT/'reports/sft-v2-rank16-resumed-20260924/summary.json').read_text())['results'][control]
for rownum,a in enumerate(['control','candidate','deepseek'],6):
    for col,metric in zip('BCD',['COMET','BLEU','chrF']):check_value('v2容量对照',f'{col}{rownum}',paired['aggregate_metrics'][metric][a])
    check_formula('v2容量对照',f'B{rownum}',f"AVERAGE('v2容量逐条'!{'JKL'[rownum-6]}5:{'JKL'[rownum-6]}204)")
    values=[None]*5 if rownum==8 else [[control_result,result][rownum-6]['selected_valid_loss'],6928,6928,193092,[control_result,result][rownum-6]['trainable_parameters']]
    for col,value in zip('EFGHI',values):check_value('v2容量对照',f'{col}{rownum}',value)
for i,(name,candidate,reference) in enumerate([('candidate_minus_control',7,6),('candidate_minus_deepseek',7,8)]):
    for j,metric in enumerate(['COMET','BLEU','chrF']):
        r=12+i*3+j; v=paired['contrasts'][name][metric]
        for col,value in zip('CDEF',[v['delta'],*v['paired_group_bootstrap_95_percent'],2000]):check_value('v2容量对照',f'{col}{r}',value)
        check_formula('v2容量对照',f'C{r}',f'{"BCD"[j]}{candidate}-{"BCD"[j]}{reference}')
for i,c in enumerate(result['checkpoints']):
    r=i+23
    for col,value in zip('ABCD',[str(c['step']),control_result['checkpoints'][i]['loss'],c['loss'],c['loss']-control_result['checkpoints'][i]['loss']]):check_value('v2容量对照',f'{col}{r}',value)
    check_formula('v2容量对照',f'D{r}',f'C{r}-B{r}')
for r,source_row in enumerate([6,7,8],23):
    check_formula('v2容量对照',f'F{r}',f'A{source_row}')
    for col,metric_col,metric in zip('GHI','BCD',['COMET','BLEU','chrF']):
        check_formula('v2容量对照',f'{col}{r}',f'{metric_col}{source_row}-{metric_col}$8')
        check_value('v2容量对照',f'{col}{r}',paired['aggregate_metrics'][metric][['control','candidate','deepseek'][source_row-6]]-paired['aggregate_metrics'][metric]['deepseek'])
training=json.loads((REPORT/'training_steps.json').read_text())[arm]
check(len(training)==6928 and [r['step'] for r in training]==list(range(1,6929)),'Step coverage differs')
check(sum(r['supervised_tokens'] for r in training)==193092,'Supervised token count differs')
fields=('step','segment_id','loss','gradient_norm_before_clip','seconds','complete_tokens','supervised_tokens','peak_metal_gb','active_metal_gb')
for r,item in enumerate(training,6):
    for col,key in zip('ABCDEFGHI',fields):check_value('rank32训练记录',f'{col}{r}',item[key])
counts['training_steps_verified']=len(training);counts['window_formulas_verified']=0
for i in range(70):
    chunk=training[i*100:(i+1)*100]; tokens=sum(r['supervised_tokens'] for r in chunk)
    lo,hi,r=chunk[0]['step']+5,chunk[-1]['step']+5,i+6
    expected=[chunk[-1]['step'],sum(s['loss']*s['supervised_tokens'] for s in chunk)/tokens,
              sum(s['gradient_norm_before_clip'] for s in chunk)/len(chunk),sum(s['seconds'] for s in chunk)/len(chunk),
              max(s['peak_metal_gb'] for s in chunk),sum(s['supervised_tokens'] for s in training[:(i+1)*100])]
    for col,value in zip('KLMNOP',expected):check_value('rank32训练记录',f'{col}{r}',value)
    formulas=[f'SUMPRODUCT(C{lo}:C{hi},G{lo}:G{hi})/SUM(G{lo}:G{hi})',f'AVERAGE(D{lo}:D{hi})',f'AVERAGE(E{lo}:E{hi})',f'MAX(H{lo}:H{hi})',f'SUM(G$6:G{hi})']
    for col,formula in zip('LMNOP',formulas):check_formula('rank32训练记录',f'{col}{r}',formula);counts['window_formulas_verified']+=1
new_bindings=[]
for part in new.charts:
    if hashlib.sha256(new.z.read(part)).hexdigest() not in old_chart_bytes:
        xml=ET.fromstring(new.z.read(part))
        new_bindings.append(tuple(x.text.replace('$','') for x in xml.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/chart}f')))
expected_bindings=[("'v2容量对照'!F23:F25",f"'v2容量对照'!{col}23:{col}25") for col in 'GHI']
expected_bindings.append(("'v2容量对照'!A23:A29","'v2容量对照'!B23:B29","'v2容量对照'!A23:A29","'v2容量对照'!C23:C29"))
expected_bindings.extend(("'rank32训练记录'!K6:K75",f"'rank32训练记录'!{c}6:{c}75") for c in 'LMNOP')
check(Counter(new_bindings)==Counter(expected_bindings),'Chart bindings differ')
counts['new_chart_bindings_verified']=len(new_bindings)
for name,info in new.sheets.items():
    for ref,cell in info['cells'].items():
        if cell['value'] in {'#REF!','#DIV/0!','#VALUE!','#NAME?','#N/A','#NUM!','#NULL!','#SPILL!','#CALC!'}:errors.append(f'Formula error {name}!{ref}')
source_hash,staged_hash=sha(CURRENT),sha(STAGED)
check(source_hash==receipt['prior_sha256'] and staged_hash==receipt['staged_sha256'],'Workbook hashes differ')
check(receipt['report_manifest_sha256']==sha(REPORT/'analysis-manifest.json'),'Report changed')
check(old.z.testzip() is None and new.z.testzip() is None,'ZIP integrity failed')
out={'utc':datetime.now(timezone.utc).isoformat(),'status':'PASS' if not errors else 'FAILED','source_sha256':source_hash,'staged_sha256':staged_hash,'counts':counts,'error_count':len(errors),'errors':errors[:100],'chart_bindings':new_bindings}
(QUEUE/'rank32-workbook-preservation-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False))
if errors:raise SystemExit(1)
