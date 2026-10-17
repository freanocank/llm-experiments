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
STAGED = FOLDER / '.grpo-seed-replication-staging.xlsx'
REPORT = ROOT / 'reports/strong-sft-grpo-low-lr-20260924'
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
expected_new = ['GRPO种子对照','GRPO种子43训练','GRPO种子44训练','GRPO种子逐条']
if list(new.sheets) != list(old.sheets)+expected_new:
    errors.append('Worksheet names/order differ')
if len(old.sheets)!=56 or len(new.sheets)!=60 or len(old.charts)!=127 or len(new.charts)!=135:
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
if new.tables['TranslationReview'].attrib.get('ref') != 'A4:BH204':
    errors.append('Review table extent differs')
for name, extent in [('SeedReplicationReview','A4:S204'),('Seed43Training','A5:I1008'),('Seed44Training','A5:I1008')]:
    if name not in new.tables or new.tables[name].attrib.get('ref') != extent:
        errors.append('New table extent differs: '+name)
if canonical(old.tables['TranslationReview'].find('s:tableStyleInfo',NS)) != canonical(new.tables['TranslationReview'].find('s:tableStyleInfo',NS)):
    errors.append('Reviewer table style changed')
old_columns=[canonical(x) for x in old.tables['TranslationReview'].find('s:tableColumns',NS)]
new_columns=[canonical(x) for x in new.tables['TranslationReview'].find('s:tableColumns',NS)]
if new_columns[:len(old_columns)]!=old_columns:errors.append('Existing reviewer columns changed')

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



for n in range(1,59):
    check(col_attributes(old,'逐条对照',n)==col_attributes(new,'逐条对照',n),'Old column attributes changed '+column(n))
check(set(new.tables)==set(old.tables)|{'SeedReplicationReview','Seed43Training','Seed44Training'},'Table identities differ')
aggregate=json.loads((ROOT/'reports/grpo-half-lr-replication-queue-20260927/three-seed-manual-audit-20260927.json').read_text())
reports={}
for seed in (42,43,44):
    folder=ROOT/'reports'/('strong-sft-grpo-low-lr-20260924' if seed==42 else f'grpo-half-lr-seed{seed}-20260927')
    data=json.loads((folder/'comparison.local.json').read_text())
    check(len(data)==200 and len({r['segment_id'] for r in data})==200,'Source population differs')
    reports[seed]={'rows':data,'by_id':{r['segment_id']:r for r in data},'summary':json.loads((folder/'summary.json').read_text())}
rows=reports[42]['rows']
for r in range(5,205):
    sid=old.value('逐条对照',f'K{r}')
    for seed,col in [(43,'BG'),(44,'BH')]:
        check_value('逐条对照',f'{col}{r}',reports[seed]['by_id'][sid]['G'])
        counts['appended_translations']+=1
for sheet,cols,end in [('逐条对照','J',205),('共享资料逐条','LM',405),('v2秩逐条','GH',205),('v2轮数逐条','HI',205),('v2容量逐条','HI',205),('G与低LR逐条','JK',205),('GRPO半LR逐条','HI',205)]:
    for r in range(5,end):
        for col in cols:
            check(old.value(sheet,f'{col}{r}')==new.value(sheet,f'{col}{r}'),f'Human note changed {sheet}!{col}{r}')
            counts['preserved_manual_notes']+=1
for i,x in enumerate(rows):
    r=i+5;a=reports[43]['by_id'][x['segment_id']];b=reports[44]['by_id'][x['segment_id']]
    expected=[i+1,x['key'],x['source'],x['reference'],x['G'],a['G'],b['G'],x['deepseek'],None,None,x['G_COMET'],a['G_COMET'],b['G_COMET'],x['deepseek_COMET'],b['G_COMET']-x['deepseek_COMET'],b['G_COMET']-a['G_COMET'],x['S'],x['segment_id'],x['group_id']]
    for n,v in enumerate(expected,1):check_value('GRPO种子逐条',f'{column(n)}{r}',v)
    check_formula('GRPO种子逐条',f'O{r}',f'M{r}-N{r}');check_formula('GRPO种子逐条',f'P{r}',f'M{r}-L{r}')
    counts['new_review_rows']+=1
dv=new.sheets['GRPO种子逐条']['xml'].find('s:dataValidations/s:dataValidation',NS)
check(dv is not None and dv.attrib.get('sqref')=='I5:I204','New preference dropdown differs')
if dv is not None:check(dv.findtext('s:formula1','',NS)=='"种子42,种子43,种子44,DeepSeek,原SFT,并列,均需修改"','Reviewer choices differ')
for name,n in [('GRPO种子逐条','4'),('GRPO种子43训练','5'),('GRPO种子44训练','5')]:
    pane=new.sheets[name]['xml'].find('s:sheetViews/s:sheetView/s:pane',NS)
    check(pane is not None and pane.attrib.get('ySplit')==n,'Frozen header differs '+name)
for c,m in zip('BCD',['COMET','BLEU','chrF']):
    check_value('GRPO种子对照',f'{c}5',reports[44]['summary']['aggregate_metrics'][m]['S'])
    check_value('GRPO种子对照',f'{c}11',aggregate['DeepSeek_ten_round_statistics'][m]['mean'])
    check_value('GRPO种子对照',f'{c}12',reports[44]['summary']['aggregate_metrics'][m]['E'])
    for r,info in enumerate(aggregate['seeds'],6):
        check_value('GRPO种子对照',f'{c}{r}',info[m])
    check_formula('GRPO种子对照',f'{c}9',f'AVERAGE({c}6:{c}8)')
    check_formula('GRPO种子对照',f'{c}10',f'STDEV({c}6:{c}8)')
    check_value('GRPO种子对照',f'{c}9',aggregate['seed_statistics'][m]['mean'])
    check_value('GRPO种子对照',f'{c}10',aggregate['seed_statistics'][m]['sample_sd'])
    for r,src in zip(range(15,19),range(6,10)):
        check_formula('GRPO种子对照',f'{c}{r}',f'{c}{src}-{c}$11')
        check_value('GRPO种子对照',f'{c}{r}',new.value('GRPO种子对照',f'{c}{src}')-new.value('GRPO种子对照',f'{c}11'))
for r,info in enumerate(aggregate['seeds'],21):
    for c,v in zip('ABCDE',[info['seed'],info['COMET_p10'],info['COMET_below_0p7'],info['COMET_below_0p8'],info['format_risk_records']]):check_value('GRPO种子对照',f'{c}{r}',v)
counts['training_steps_verified']=0;counts['window_formulas_verified']=0
for seed in (43,44):
    name=f'GRPO种子{seed}训练'
    steps=[json.loads(x) for x in (ROOT/f'runs/2026-09-27_metricx_half_lr_seed{seed}_train_01/logs/train_steps.jsonl').read_text().splitlines()]
    for r,x in enumerate(steps,6):
        for c,k in zip('ABCDEFGHI',['step','segment_id','mean_reward','gradient_norm_before_clip','seconds','mean_metricx_raw','completion_tokens','peak_metal_gb','learning_rate']):check_value(name,f'{c}{r}',x[k])
    counts['training_steps_verified']+=len(steps)
    for i in range(0,len(steps),20):
        chunk=steps[i:i+20];lo,hi,r=i+6,i+len(chunk)+5,i//20+6
        vals=[chunk[-1]['step'],sum(x['mean_reward'] for x in chunk)/len(chunk),sum(x['gradient_norm_before_clip'] for x in chunk)/len(chunk),sum(x['seconds'] for x in chunk)/len(chunk),max(x['peak_metal_gb'] for x in chunk)]
        for c,v in zip('KLMNO',vals):check_value(name,f'{c}{r}',v)
        for c,f in zip('LMNO',[f'AVERAGE(C{lo}:C{hi})',f'AVERAGE(D{lo}:D{hi})',f'AVERAGE(E{lo}:E{hi})',f'MAX(H{lo}:H{hi})']):check_formula(name,f'{c}{r}',f);counts['window_formulas_verified']+=1
new_bindings=[]
for part in new.charts:
    if hashlib.sha256(new.z.read(part)).hexdigest() not in old_chart_bytes:
        xml=ET.fromstring(new.z.read(part));new_bindings.append(tuple(x.text.replace('$','') for x in xml.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/chart}f')))
expected_bindings=[(f"'GRPO种子{seed}训练'!K6:K56",f"'GRPO种子{seed}训练'!{c}6:{c}56") for seed in (43,44) for c in 'LMNO']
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
