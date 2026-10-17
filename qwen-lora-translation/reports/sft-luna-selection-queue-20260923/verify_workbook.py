#!/usr/bin/env python3
"""Independent read-only XML check before appending Luna trial to the reviewer workbook."""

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
STAGED = FOLDER / '.luna-selection-staging.xlsx'
REPORT = ROOT / 'reports/sft-luna-selection-20260923'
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


receipt = json.loads((QUEUE / 'workbook-update-receipt.json').read_text())
old, new = Book(CURRENT), Book(STAGED)
rows = json.loads((REPORT / 'comparison.local.json').read_text())
steps = json.loads((REPORT / 'training_steps.json').read_text())
summary = json.loads((REPORT / 'summary.json').read_text())
ten = json.loads((ROOT / 'reports/deepseek-repeat-scores-20260923/summary.json').read_text())
errors = []
counts = {'preserved_old_cells': 0, 'preserved_styles': 0,
          'preserved_manual_notes': 0, 'appended_translations': 0,
          'new_review_rows': 0, 'new_training_steps': 0,
          'old_charts': len(old.charts), 'new_charts': len(new.charts)}
expected_new = ['Luna筛选矩阵', 'Luna筛选训练明细', 'Luna筛选逐条评分']
if list(new.sheets) != list(old.sheets) + expected_new:
    errors.append('Worksheet names/order differ')
if len(old.sheets) != 34 or len(new.sheets) != 37 or len(old.charts) != 80 or len(new.charts) != 85:
    errors.append('Sheet/chart count differs')
for name, info in old.sheets.items():
    for ref, before in info['cells'].items():
        if name == '逐条对照' and ref == 'A2':
            continue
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
if new.tables.get('TranslationReview') is None or new.tables['TranslationReview'].attrib.get('ref') != 'A4:AL204':
    errors.append('Review table extent differs')
if new.tables.get('LunaSelectionReview') is None or new.tables['LunaSelectionReview'].attrib.get('ref') != 'A4:M204':
    errors.append('New narrow review table extent differs')
if new.tables.get('LunaSelectionSFTSteps') is None or new.tables['LunaSelectionSFTSteps'].attrib.get('ref') != 'A4:J6932':
    errors.append('New training table extent differs')
if canonical(old.tables['TranslationReview'].find('s:tableStyleInfo', NS)) != canonical(new.tables['TranslationReview'].find('s:tableStyleInfo', NS)):
    errors.append('Reviewer table style changed')
old_columns = [canonical(x) for x in old.tables['TranslationReview'].find('s:tableColumns', NS)]
new_columns = [canonical(x) for x in new.tables['TranslationReview'].find('s:tableColumns', NS)]
if new_columns[:len(old_columns)] != old_columns:
    errors.append('Existing reviewer table columns changed')
by_id = {r['segment_id']: r for r in rows}
if len(rows) != 200 or len(by_id) != 200 or len(steps) != 6928:
    errors.append('Source row/step counts differ')
for i in range(200):
    row_number = i + 5
    key = new.value('逐条对照', f'K{row_number}')
    data = by_id.get(key)
    if old.value('逐条对照', f'J{row_number}') == new.value('逐条对照', f'J{row_number}'):
        counts['preserved_manual_notes'] += 1
    else:
        errors.append(f'Human note changed J{row_number}')
    if not data or new.value('逐条对照', f'AL{row_number}') != data['luna_selection_only']:
        errors.append(f'Appended translation differs AL{row_number}')
    else:
        counts['appended_translations'] += 1
    if data:
        expected = [i + 1, data['key'], data['source'], data['reference'],
            data['expanded_depth32_lore_ui'], data['luna_selection_only'], data['deepseek'],
            data['expanded_depth32_lore_ui_COMET'], data['luna_selection_only_COMET'],
            data['deepseek_COMET']]
        if any(not equal(new.value('Luna筛选逐条评分', f'{column(j)}{row_number}'), value)
               for j, value in enumerate(expected, 1)):
            errors.append(f'Narrow review row differs {row_number}')
        else:
            counts['new_review_rows'] += 1
    if new.formula('Luna筛选逐条评分', f'K{row_number}') != f'I{row_number}-H{row_number}':
        errors.append(f'Narrow review delta formula differs {row_number}')
    if new.value('Luna筛选逐条评分', f'L{row_number}') is not None or new.value('Luna筛选逐条评分', f'M{row_number}') is not None:
        errors.append(f'Human input cells were pre-filled {row_number}')
for i, step in enumerate(steps, 5):
    expected = ['Luna筛选SFT', step['step'], step['segment_id'], step['loss'],
                step['gradient_norm_before_clip'], step['seconds'], step['complete_tokens'],
                step['supervised_tokens'], step['peak_metal_gb'], step['active_metal_gb']]
    if any(not equal(new.value('Luna筛选训练明细', f'{column(j)}{i}'), value)
           for j, value in enumerate(expected, 1)):
        errors.append(f'Training record differs {i}')
    else:
        counts['new_training_steps'] += 1
for metric, col in (('COMET', 'B'), ('BLEU', 'C'), ('chrF', 'D')):
    for line, arm in ((6, 'expanded_depth32_lore_ui'), (7, 'luna_selection_only'), (8, 'deepseek')):
        if not equal(new.value('Luna筛选矩阵', f'{col}{line}'), summary['aggregate_metrics'][metric][arm]):
            errors.append(f'Matrix metric differs {metric}/{arm}')
    if not equal(new.value('Luna筛选矩阵', f'{col}9'), ten['ten_round_statistics'][metric]['mean']):
        errors.append(f'DeepSeek ten-round mean differs {metric}')
for window in range(70):
    segment = steps[window * 100:(window + 1) * 100]
    tokens = sum(s['supervised_tokens'] for s in segment)
    expected = [segment[-1]['step'], sum(s['loss'] * s['supervised_tokens'] for s in segment) / tokens,
                sum(s['gradient_norm_before_clip'] for s in segment) / len(segment),
                sum(s['seconds'] for s in segment) / len(segment),
                max(s['peak_metal_gb'] for s in segment), len(segment)]
    for col, value in zip('PQRSTU', expected):
        ref = f'{col}{window + 5}'
        if not new.formula('Luna筛选矩阵', ref) or not equal(new.value('Luna筛选矩阵', ref), value):
            errors.append('Training window formula/value differs ' + ref)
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
(QUEUE / 'workbook-preservation-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False))
if result['status'] != 'PASS':
    raise SystemExit(1)
