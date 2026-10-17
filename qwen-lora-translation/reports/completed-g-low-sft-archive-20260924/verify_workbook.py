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
STAGED = FOLDER / '.g-low-sft-staging.xlsx'
REPORT = ROOT / 'reports/strong-sft-grpo-g-20260924'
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


receipt = json.loads((QUEUE/'workbook-update-receipt.json').read_text())
old, new = Book(CURRENT), Book(STAGED)
rows = json.loads((REPORT/'comparison.local.json').read_text())
summary = json.loads((REPORT/'summary.json').read_text())
errors = []
counts = {'preserved_old_cells':0,'preserved_styles':0,'preserved_manual_notes':0,
          'appended_translations':0,'new_review_rows':0,'old_charts':len(old.charts),'new_charts':len(new.charts)}
expected_new = ['G与低LR结果','G训练记录','低LR SFT训练','G与低LR逐条']
if list(new.sheets) != list(old.sheets)+expected_new:
    errors.append('Worksheet names/order differ')
if len(old.sheets)!=49 or len(new.sheets)!=53 or len(old.charts)!=115 or len(new.charts)!=123:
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
if new.tables['TranslationReview'].attrib.get('ref') != 'A4:BE204':
    errors.append('Review table extent differs')
for name, extent in [('StrongGLowSFTReview','A4:T204'),('StrongGTraining','A5:I1008'),('LowLRSFTTraining','A5:I10397')]:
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


for n in range(1,55):
    check(col_attributes(old,'逐条对照',n)==col_attributes(new,'逐条对照',n),
          'Old review column attributes changed '+column(n))
check(set(new.tables)==set(old.tables)|{'StrongGLowSFTReview','StrongGTraining','LowLRSFTTraining'},'Table identities differ')
check(len(rows)==200 and len({r['segment_id'] for r in rows})==200,'Source population differs')
low_report=ROOT/'reports/sft-v2-low-lr-20260924'
low=json.loads((low_report/'summary.json').read_text())
low_rows=json.loads((low_report/'comparison.local.json').read_text())
by_id={r['segment_id']:r for r in rows}; by_low={r['segment_id']:r for r in low_rows}
for rownum in range(5,205):
    sid=old.value('逐条对照',f'K{rownum}')
    for col,value in [('BC',by_id[sid]['G']),('BD',by_low[sid]['low_lr_1p25']),('BE',by_low[sid]['low_lr_1p5'])]:
        check_value('逐条对照',f'{col}{rownum}',value)
        counts['appended_translations']+=1
for sheet,cols,end in [('逐条对照','J',205),('共享资料逐条','LM',405),
    ('v2秩逐条','GH',205),('v2轮数逐条','HI',205),('v2容量逐条','HI',205)]:
    for rownum in range(5,end):
        for col in cols:
            check(old.value(sheet,f'{col}{rownum}')==new.value(sheet,f'{col}{rownum}'),f'Human note changed {sheet}!{col}{rownum}')
            counts['preserved_manual_notes']+=1
for i,item in enumerate(rows):
    rownum=i+5;l=by_low[item['segment_id']]
    expected=[i+1,item['key'],item['source'],item['reference'],item['S'],item['G'],l['low_lr_1p25'],l['low_lr_1p5'],item['deepseek'],None,None,
      item['S_COMET'],item['G_COMET'],l['low_lr_1p25_COMET'],l['low_lr_1p5_COMET'],item['deepseek_COMET'],
      item['G_COMET']-item['S_COMET'],l['low_lr_1p5_COMET']-item['S_COMET'],item['segment_id'],item['group_id']]
    for n,value in enumerate(expected,1):check_value('G与低LR逐条',f'{column(n)}{rownum}',value)
    check_formula('G与低LR逐条',f'Q{rownum}',f'M{rownum}-L{rownum}')
    check_formula('G与低LR逐条',f'R{rownum}',f'O{rownum}-L{rownum}')
    counts['new_review_rows']+=1
dv=new.sheets['G与低LR逐条']['xml'].find('s:dataValidations/s:dataValidation',NS)
check(dv is not None and dv.attrib.get('sqref')=='J5:J204','New preference dropdown differs')
if dv is not None:check(dv.findtext('s:formula1','',NS)=='"原SFT,G,低LR 1.25轮,低LR 1.5轮,DeepSeek,并列,均需修改"','Reviewer choices differ')
for name,frozen in [('G与低LR逐条','4'),('G训练记录','5'),('低LR SFT训练','5')]:
    pane=new.sheets[name]['xml'].find('s:sheetViews/s:sheetView/s:pane',NS)
    check(pane is not None and pane.attrib.get('ySplit')==frozen,'Frozen header differs '+name)
expected_metrics=[
    [low['aggregate_metrics'][m]['epoch_1p0'] for m in ['COMET','BLEU','chrF']],
    [summary['aggregate_metrics'][m]['G'] for m in ['COMET','BLEU','chrF']],
    [low['aggregate_metrics'][m]['low_lr_1p25'] for m in ['COMET','BLEU','chrF']],
    [low['aggregate_metrics'][m]['low_lr_1p5'] for m in ['COMET','BLEU','chrF']],
    [low['aggregate_metrics'][m]['deepseek_original'] for m in ['COMET','BLEU','chrF']],
    [.8462743439972401,46.52903088768951,55.26335812341712]]
for rownum,values in enumerate(expected_metrics,5):
    for col,v in zip('BCD',values):check_value('G与低LR结果',f'{col}{rownum}',v)
for col,m in zip('BCD',['COMET','BLEU','chrF']):
    check_formula('G与低LR结果',f'{col}23',f'{col}8-{col}5')
    check_value('G与低LR结果',f'{col}23',low['aggregate_metrics'][m]['low_lr_1p5']-low['aggregate_metrics'][m]['epoch_1p0'])
for r,c in enumerate(low['result']['checkpoints'],17):
    for col,v in zip('ABCD',[str(c['epoch'])+'轮',c['loss'],c['step'],'是' if c['step']==6928 else '否']):
        # JS labels stringify 1.0 as 1.
        if col=='A':v=f"{c['epoch']:g}轮"
        check_value('G与低LR结果',f'{col}{r}',v)
for r,c in enumerate(summary['checkpoints']['G'],17):
    for col,v in zip('EFG',[c['step'],c['valid_MetricX'],'是' if c['step']==250 else '否']):check_value('G与低LR结果',f'{col}{r}',v)
gsteps=[json.loads(x) for x in (ROOT/'runs/2026-09-24_metricx_strong_sft_grpo_g_01/logs/train_steps.jsonl').read_text().splitlines()]
ssteps=[json.loads(x) for x in (ROOT/'reports/sft-v2-low-lr-progress-20260924-final/train_steps_snapshot.jsonl').read_text().splitlines()]
counts['training_steps_verified']=0;counts['window_formulas_verified']=0
for name,data,is_g,size in [('G训练记录',gsteps,True,20),('低LR SFT训练',ssteps,False,100)]:
    fields=('step','segment_id','mean_reward' if is_g else 'loss','gradient_norm_before_clip','seconds',
            'mean_metricx_raw' if is_g else 'complete_tokens','completion_tokens' if is_g else 'supervised_tokens',
            'peak_metal_gb','learning_rate' if is_g else 'active_metal_gb')
    for r,item in enumerate(data,6):
        for col,key in zip('ABCDEFGHI',fields):check_value(name,f'{col}{r}',item[key])
    counts['training_steps_verified']+=len(data)
    for i in range(0,len(data),size):
        chunk=data[i:i+size];lo,hi,r=i+6,i+len(chunk)+5,i//size+6
        measure=sum(s['mean_reward'] for s in chunk)/len(chunk) if is_g else sum(s['loss']*s['supervised_tokens'] for s in chunk)/sum(s['supervised_tokens'] for s in chunk)
        expected=[chunk[-1]['step'],measure,sum(s['gradient_norm_before_clip'] for s in chunk)/len(chunk),sum(s['seconds'] for s in chunk)/len(chunk),max(s['peak_metal_gb'] for s in chunk)]
        for col,value in zip('KLMNO',expected):check_value(name,f'{col}{r}',value)
        formulas=[f'AVERAGE(C{lo}:C{hi})' if is_g else f'SUMPRODUCT(C{lo}:C{hi},G{lo}:G{hi})/SUM(G{lo}:G{hi})',f'AVERAGE(D{lo}:D{hi})',f'AVERAGE(E{lo}:E{hi})',f'MAX(H{lo}:H{hi})']
        for col,formula in zip('LMNO',formulas):check_formula(name,f'{col}{r}',formula);counts['window_formulas_verified']+=1
new_bindings=[]
for part in new.charts:
    if hashlib.sha256(new.z.read(part)).hexdigest() not in old_chart_bytes:
        xml=ET.fromstring(new.z.read(part))
        new_bindings.append(tuple(x.text.replace('$','') for x in xml.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/chart}f')))
expected_bindings=[]
for name,end in [('G训练记录',56),('低LR SFT训练',109)]:
    expected_bindings.extend((f"'{name}'!K6:K{end}",f"'{name}'!{c}6:{c}{end}") for c in 'LMNO')
check(Counter(new_bindings)==Counter(expected_bindings),'New chart data bindings differ')
counts['new_chart_bindings_verified']=len(new_bindings)
for name,info in new.sheets.items():
    for ref,cell in info['cells'].items():
        if cell['value'] in {'#REF!','#DIV/0!','#VALUE!','#NAME?','#N/A','#NUM!','#NULL!','#SPILL!','#CALC!'}:errors.append(f'Formula error {name}!{ref}')
source_hash,staged_hash=sha(CURRENT),sha(STAGED)
check(source_hash==receipt['prior_sha256'] and staged_hash==receipt['staged_sha256'],'Workbook hashes differ')
check(old.z.testzip() is None and new.z.testzip() is None,'ZIP integrity failed')
out={'utc':datetime.now(timezone.utc).isoformat(),'status':'PASS' if not errors else 'FAILED','source_sha256':source_hash,'staged_sha256':staged_hash,'counts':counts,'error_count':len(errors),'errors':errors[:100],'chart_bindings':new_bindings}
(QUEUE/'workbook-preservation-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(out,ensure_ascii=False))
if errors:raise SystemExit(1)
