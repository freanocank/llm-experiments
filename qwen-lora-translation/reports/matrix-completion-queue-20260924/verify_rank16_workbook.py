#!/usr/bin/env python3
"""Independent read-only XML preservation check for the completed rank16 append."""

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
STAGED = FOLDER / '.rank16-completion-staging.xlsx'
REPORT = ROOT / 'reports/sft-v2-rank16-vs-rank8-20260924'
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


receipt = json.loads((QUEUE/'rank16-workbook-update-receipt.json').read_text())
old, new = Book(CURRENT), Book(STAGED)
rows = json.loads((REPORT/'comparison.local.json').read_text())
summary = json.loads((REPORT/'summary.json').read_text())
errors = []
counts = {'preserved_old_cells':0,'preserved_styles':0,'preserved_manual_notes':0,
          'appended_translations':0,'new_review_rows':0,'old_charts':len(old.charts),'new_charts':len(new.charts)}
expected_new = ['v2秩对照','v2秩训练','v2秩逐条']
if list(new.sheets) != list(old.sheets)+expected_new:
    errors.append('Worksheet names/order differ')
if len(old.sheets)!=40 or len(new.sheets)!=43 or len(old.charts)!=88 or len(new.charts)!=97:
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
if new.tables['TranslationReview'].attrib.get('ref') != 'A4:AY204':
    errors.append('Review table extent differs')
for name, extent in [('Rank16TranslationReview','A4:N204'),('Rank16TrainingSteps','A5:I6933')]:
    if name not in new.tables or new.tables[name].attrib.get('ref') != extent:
        errors.append('New table extent differs: '+name)
if canonical(old.tables['TranslationReview'].find('s:tableStyleInfo',NS)) != canonical(new.tables['TranslationReview'].find('s:tableStyleInfo',NS)):
    errors.append('Reviewer table style changed')
old_columns=[canonical(x) for x in old.tables['TranslationReview'].find('s:tableColumns',NS)]
new_columns=[canonical(x) for x in new.tables['TranslationReview'].find('s:tableColumns',NS)]
if new_columns[:len(old_columns)]!=old_columns:
    errors.append('Existing reviewer columns changed')
by_id = {r['segment_id']:r for r in rows}
full_rows = json.loads((ROOT/'reports/sft-v2-rank16-resumed-20260924/comparison.local.json').read_text())
for i in range(200):
    line = i + 5
    key = new.value('逐条对照', f'K{line}')
    data = by_id[key]
    assert old.value('逐条对照', f'J{line}') == new.value('逐条对照', f'J{line}')
    counts['preserved_manual_notes'] += 1
    assert new.value('逐条对照', f'AY{line}') == data['candidate']
    counts['appended_translations'] += 1
for i,data in enumerate(rows):
    line = i + 5
    expected = [i+1, full_rows[i]['key'], data['source'], data['reference'], data['control'],data['candidate'],
                None,None,data['deepseek'],data['control_COMET'],data['candidate_COMET'],data['deepseek_COMET'],
                data['candidate_COMET']-data['control_COMET'],data['segment_id']]
    for n,value in enumerate(expected,1):
        if not equal(new.value('v2秩逐条', f'{column(n)}{line}'),value):
            errors.append('New reviewer data differs '+str(line)+'/'+str(n))
    assert new.formula('v2秩逐条',f'M{line}') == f'K{line}-J{line}'
    counts['new_review_rows'] += 1
for rownum,arm in enumerate(('control','candidate','deepseek'),6):
    for col,metric in zip('BCD',('COMET','BLEU','chrF')):
        if not equal(new.value('v2秩对照',f'{col}{rownum}'),summary['aggregate_metrics'][metric][arm]):
            errors.append('Aggregate differs '+arm+'/'+metric)
for i,name in enumerate(('candidate_minus_control','candidate_minus_deepseek')):
    for j,metric in enumerate(('COMET','BLEU','chrF')):
        rownum = 11 + i*3 + j
        value = summary['contrasts'][name][metric]
        for col,v in zip('CDE',[value['delta'],*value['paired_group_bootstrap_95_percent']]):
            if not equal(new.value('v2秩对照',f'{col}{rownum}'),v):
                errors.append('Interval differs '+name+'/'+metric)
        metric_col = 'BCD'[j]
        assert new.formula('v2秩对照',f'C{rownum}') == f'{metric_col}7-{metric_col}{6 if i == 0 else 8}'
training_run = ROOT/'runs/2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01'
training = [json.loads(x) for x in (training_run/'logs/train_steps.jsonl').read_text().splitlines()]
result = json.loads((training_run/'outputs/result.json').read_text())
for i,row in enumerate(training):
    for col,key in zip('ABCDEFGHI',('step','segment_id','loss','gradient_norm_before_clip','seconds','complete_tokens','supervised_tokens','peak_metal_gb','active_metal_gb')):
        if not equal(new.value('v2秩训练',f'{col}{i+6}'),row[key]):
            errors.append('Training data differs '+str(i+1)+'/'+key)
for i in range(70):
    chunk = training[i*100:(i+1)*100]
    tokens = sum(x['supervised_tokens'] for x in chunk)
    expected = [chunk[-1]['step'],sum(x['loss']*x['supervised_tokens'] for x in chunk)/tokens,
                sum(x['gradient_norm_before_clip'] for x in chunk)/len(chunk),
                sum(x['seconds'] for x in chunk)/len(chunk),max(x['peak_metal_gb'] for x in chunk),
                sum(x['supervised_tokens'] for x in training[:(i+1)*100])]
    for col,v in zip('KLMNOP',expected):
        if not equal(new.value('v2秩训练',f'{col}{i+6}'),v):
            errors.append('Window calculation differs '+str(i)+'/'+col)
    for col in 'LMNOP':
        if not new.formula('v2秩训练',f'{col}{i+6}'):
            errors.append('Window formula missing '+col+str(i+6))
for i,c in enumerate(result['checkpoints'],67):
    assert new.value('v2秩对照',f'A{i}') == c['step']
    assert equal(new.value('v2秩对照',f'C{i}'),c['loss'])
counts['training_steps_verified'] = len(training)
counts['window_formulas_verified'] = 350
counts['shared_assets_manual_cells_preserved'] = 0
for rownum in range(5,405):
    for col in 'LM':
        assert old.value('共享资料逐条',f'{col}{rownum}') == new.value('共享资料逐条',f'{col}{rownum}')
        counts['shared_assets_manual_cells_preserved'] += 1
new_bindings = []
for part in new.charts:
    if hashlib.sha256(new.z.read(part)).hexdigest() not in old_chart_bytes:
        chart_xml = ET.fromstring(new.z.read(part))
        new_bindings.append(tuple(x.text.replace('$','') for x in chart_xml.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/chart}f')))
expected_bindings = [("'v2秩对照'!A23:A24",f"'v2秩对照'!{col}23:{col}24") for col in 'BCD']
expected_bindings.append(("'v2秩对照'!A67:A73","'v2秩对照'!B67:B73","'v2秩对照'!A67:A73","'v2秩对照'!C67:C73"))
expected_bindings.extend(("'v2秩训练'!K6:K75",f"'v2秩训练'!{col}6:{col}75") for col in 'LMNOP')
if Counter(new_bindings) != Counter(expected_bindings):
    errors.append('New chart source references differ')
counts['new_chart_bindings_verified'] = len(new_bindings)
for name, info in new.sheets.items():
    for ref, cell in info['cells'].items():
        if cell['value'] in {'#REF!', '#DIV/0!', '#VALUE!', '#NAME?', '#N/A', '#NUM!', '#NULL!', '#SPILL!', '#CALC!'}:
            errors.append(f'Formula error {name}!{ref}')
result = {'utc': datetime.now(timezone.utc).isoformat(),
          'status': 'PASS' if not errors else 'FAILED',
          'source_sha256': sha(CURRENT), 'staged_sha256': sha(STAGED),
          'counts': counts, 'error_count': len(errors), 'errors': errors[:100]}
if result['source_sha256'] != receipt['prior_sha256'] or result['staged_sha256'] != receipt['staged_sha256']:
    result['errors'].append('Workbook hashes differ from staging receipt')
    result['status'] = 'FAILED'
(QUEUE / 'rank16-workbook-preservation-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False))
if result['status'] != 'PASS':
    raise SystemExit(1)
