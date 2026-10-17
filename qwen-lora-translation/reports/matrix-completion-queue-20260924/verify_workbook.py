#!/usr/bin/env python3
"""Independent read-only XML check before appending paired shared-assets matrix to the reviewer workbook."""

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
STAGED = FOLDER / '.matrix-completion-staging.xlsx'
REPORT = ROOT / 'reports/shared-assets-valid-20260924'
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
expected_new = ['共享资料矩阵','共享资料逐条','共享资料逐项评分']
if list(new.sheets) != list(old.sheets)+expected_new:
    errors.append('Worksheet names/order differ')
if len(old.sheets)!=37 or len(new.sheets)!=40 or len(old.charts)!=85 or len(new.charts)!=88:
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
if new.tables['TranslationReview'].attrib.get('ref')!='A4:AX204':
    errors.append('Review table extent differs')
for name, extent in [('SharedAssetsReview','A4:N404'),('SharedAssetsScores','A4:Q204')]:
    if name not in new.tables or new.tables[name].attrib.get('ref')!=extent:
        errors.append('New table extent differs: '+name)
if canonical(old.tables['TranslationReview'].find('s:tableStyleInfo',NS)) != canonical(new.tables['TranslationReview'].find('s:tableStyleInfo',NS)):
    errors.append('Reviewer table style changed')
old_columns=[canonical(x) for x in old.tables['TranslationReview'].find('s:tableColumns',NS)]
new_columns=[canonical(x) for x in new.tables['TranslationReview'].find('s:tableColumns',NS)]
if new_columns[:len(old_columns)]!=old_columns:
    errors.append('Existing reviewer columns changed')
by_id={r['segment_id']:r for r in rows}
cells=[a+str(c) for a in 'ABCDEF' for c in (0,1)]
for i in range(200):
    line=i+5
    key=new.value('逐条对照',f'K{line}')
    data=by_id[key]
    if old.value('逐条对照',f'J{line}')!=new.value('逐条对照',f'J{line}'):
        errors.append('Human note changed: '+str(line))
    else: counts['preserved_manual_notes']+=1
    for number,cell in enumerate(cells,39):
        if new.value('逐条对照',f'{column(number)}{line}')!=data[cell]:
            errors.append('Appended translation differs: '+str(line)+'/'+cell)
        else: counts['appended_translations']+=1
for i,data in enumerate(rows):
    for c in (0,1):
        line=i*2+c+5
        expected=[i+1,data['key'],c,data['source'],data['reference'],*[data[a+str(c)] for a in 'ABCDEF'],None,None,data['segment_id']]
        if any(not equal(new.value('共享资料逐条',f'{column(n)}{line}'),v) for n,v in enumerate(expected,1)):
            errors.append('New review differs: '+str(line))
        else: counts['new_review_rows']+=1
    for number,cell in enumerate(cells,6):
        if not equal(new.value('共享资料逐项评分',f'{column(number)}{i+5}'),data[cell+'_COMET']):
            errors.append('Per-row score differs: '+str(i)+'/'+cell)
for rownum,arm in enumerate('ABCDEF',6):
    for metric,left,right,delta in [('COMET','B','C','D'),('BLEU','E','F','G'),('chrF','H','I','J')]:
        for col,c in [(left,'0'),(right,'1')]:
            if not equal(new.value('共享资料矩阵',f'{col}{rownum}'),summary['splits']['valid']['aggregate_metrics'][metric][arm+c]):
                errors.append('Matrix metric differs '+metric+'/'+arm+c)
        expected=summary['splits']['valid']['contrasts']['shared_assets_'+arm]['metrics'][metric]['delta']
        if not equal(new.value('共享资料矩阵',f'{delta}{rownum}'),expected) or new.formula('共享资料矩阵',f'{delta}{rownum}')!=f'{right}{rownum}-{left}{rownum}':
            errors.append('Matrix delta differs '+metric+'/'+arm)
for i,arm in enumerate('ABCDEF'):
    for j,metric in enumerate(('COMET','BLEU','chrF')):
        line=16+3*i+j
        value=summary['splits']['valid']['contrasts']['shared_assets_'+arm]['metrics'][metric]
        expected=[value['delta'],*value['paired_group_bootstrap_95_percent']]
        if any(not equal(new.value('共享资料矩阵',f'{col}{line}'),v) for col,v in zip('CDE',expected)):
            errors.append('Interval differs '+arm+'/'+metric)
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
