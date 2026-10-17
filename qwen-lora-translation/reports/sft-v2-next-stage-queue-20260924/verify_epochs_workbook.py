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
STAGED = FOLDER / '.epochs-completion-staging.xlsx'
REPORT = ROOT / 'reports/sft-v2-rank16-epochs-20260924'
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


receipt = json.loads((QUEUE/'epochs-workbook-update-receipt.json').read_text())
old, new = Book(CURRENT), Book(STAGED)
rows = json.loads((REPORT/'comparison.local.json').read_text())
summary = json.loads((REPORT/'summary.json').read_text())
errors = []
counts = {'preserved_old_cells':0,'preserved_styles':0,'preserved_manual_notes':0,
          'appended_translations':0,'new_review_rows':0,'old_charts':len(old.charts),'new_charts':len(new.charts)}
expected_new = ['v2轮数对照','v2续训记录','v2轮数逐条']
if list(new.sheets) != list(old.sheets)+expected_new:
    errors.append('Worksheet names/order differ')
if len(old.sheets)!=43 or len(new.sheets)!=46 or len(old.charts)!=97 or len(new.charts)!=106:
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
if new.tables['TranslationReview'].attrib.get('ref') != 'A4:BA204':
    errors.append('Review table extent differs')
for name, extent in [('V2EpochTranslationReview','A4:R204'),('V2EpochTrainingSteps','A5:I10397')]:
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
    entries = book.sheets[name]['xml'].findall('s:cols/s:col', NS)
    for entry in entries:
        if int(entry.attrib['min']) <= number <= int(entry.attrib['max']):
            return {k: v for k, v in entry.attrib.items() if k not in {'min', 'max'}}
    return {}


for n in range(1, 52):
    check(col_attributes(old, '逐条对照', n) == col_attributes(new, '逐条对照', n),
          'Old review column attributes changed ' + column(n))
check(set(new.tables) == set(old.tables) | {'V2EpochTrainingSteps', 'V2EpochTranslationReview'},
      'Table identities differ')
check(len(rows) == 200 and len({r['segment_id'] for r in rows}) == 200, 'Source population differs')
by_id = {r['segment_id']: r for r in rows}
parent = json.loads((ROOT/'reports/sft-v2-rank16-resumed-20260924/comparison.local.json').read_text())
parent_by_id = {r['segment_id']: r for r in parent}
for rownum in range(5, 205):
    sid = old.value('逐条对照', f'K{rownum}')
    item = by_id[sid]
    check_value('逐条对照', f'B{rownum}', item['source'])
    check_value('逐条对照', f'C{rownum}', item['reference'])
    for col, arm in [('AZ', 'epoch_1p25'), ('BA', 'epoch_1p5')]:
        check_value('逐条对照', f'{col}{rownum}', item[arm])
        counts['appended_translations'] += 1
for sheet, cols, end, counter in [
        ('逐条对照', 'J', 205, 'preserved_manual_notes'),
        ('共享资料逐条', 'LM', 405, 'shared_assets_manual_cells_preserved'),
        ('v2秩逐条', 'GH', 205, 'rank16_manual_cells_preserved')]:
    counts[counter] = 0
    for rownum in range(5, end):
        for col in cols:
            check(old.value(sheet, f'{col}{rownum}') == new.value(sheet, f'{col}{rownum}'),
                  f'Manual evaluation changed {sheet}!{col}{rownum}')
            counts[counter] += 1

for i, item in enumerate(rows):
    rownum = i + 5
    expected = [i+1, parent_by_id[item['segment_id']]['key'], item['source'], item['reference'],
                item['epoch_1p0'], item['epoch_1p25'], item['epoch_1p5'], None, None,
                item['deepseek_original'], item['epoch_1p0_COMET'], item['epoch_1p25_COMET'],
                item['epoch_1p5_COMET'], item['deepseek_original_COMET'],
                item['epoch_1p25_COMET']-item['epoch_1p0_COMET'],
                item['epoch_1p5_COMET']-item['epoch_1p0_COMET'], item['segment_id'], item['group_id']]
    for n, value in enumerate(expected, 1):
        check_value('v2轮数逐条', f'{column(n)}{rownum}', value)
    check_formula('v2轮数逐条', f'O{rownum}', f'L{rownum}-K{rownum}')
    check_formula('v2轮数逐条', f'P{rownum}', f'M{rownum}-K{rownum}')
    counts['new_review_rows'] += 1

dv = new.sheets['v2轮数逐条']['xml'].find('s:dataValidations/s:dataValidation', NS)
check(dv is not None and dv.attrib.get('sqref') == 'H5:H204', 'Reviewer dropdown range differs')
if dv is not None:
    check(dv.attrib.get('type') == 'list' and dv.findtext('s:formula1', '', NS) ==
          '"1轮,1.25轮,1.5轮,DeepSeek,并列,均需修改"', 'Reviewer dropdown choices differ')
for name, frozen in [('v2轮数逐条', '4'), ('v2续训记录', '5')]:
    pane = new.sheets[name]['xml'].find('s:sheetViews/s:sheetView/s:pane', NS)
    check(pane is not None and pane.attrib.get('ySplit') == frozen, 'New frozen header differs ' + name)

training = [json.loads(x) for x in
    (ROOT/'reports/sft-v2-rank16-epochs-progress-20260924-final/train_steps_snapshot.jsonl').read_text().splitlines()]
check(len(training) == 10392 and [x['step'] for x in training] == list(range(1, 10393)),
      'Full training sequence differs')
check(sum(x['supervised_tokens'] for x in training) == 289933, 'Full supervised token count differs')
result = summary['result']
check(result['selected_step'] == 6928 and len(result['checkpoints']) == 3, 'Selected checkpoint differs')
arms = ['epoch_1p0', 'epoch_1p25', 'epoch_1p5', 'deepseek_original']
for rownum, arm in enumerate(arms, 6):
    for col, metric in zip('BCD', ('COMET', 'BLEU', 'chrF')):
        check_value('v2轮数对照', f'{col}{rownum}', summary['aggregate_metrics'][metric][arm])
    if rownum < 9:
        item = result['checkpoints'][rownum-6]
        expected = [item['loss'], item['step'], item['epoch'], 6928,
                    sum(x['supervised_tokens'] for x in training[:item['step']])]
    else:
        expected = [None] * 5
    for col, value in zip('EFGHI', expected):
        check_value('v2轮数对照', f'{col}{rownum}', value)

contrasts = [
    ('epoch_1p25_minus_epoch_1p0', 7, 6), ('epoch_1p5_minus_epoch_1p0', 8, 6),
    ('epoch_1p5_minus_epoch_1p25', 8, 7), ('epoch_1p25_minus_deepseek_original', 7, 9),
    ('epoch_1p5_minus_deepseek_original', 8, 9)]
for i, (name, candidate, control) in enumerate(contrasts):
    for j, metric in enumerate(('COMET', 'BLEU', 'chrF')):
        rownum = 12 + i*3 + j
        values = summary['contrasts'][name][metric]
        for col, value in zip('CDEF', [values['delta'], *values['paired_group_bootstrap_95_percent'], 2000]):
            check_value('v2轮数对照', f'{col}{rownum}', value)
        metric_col = 'BCD'[j]
        check_formula('v2轮数对照', f'C{rownum}', f'{metric_col}{candidate}-{metric_col}{control}')
for rownum, source in enumerate(range(6, 9), 32):
    for col, metric_col, source_row in [('B','B',source), ('C','B','$9'),
            ('D','C',source), ('E','C','$9'), ('F','D',source), ('G','D','$9')]:
        check_formula('v2轮数对照', f'{col}{rownum}', f'{metric_col}{source_row}')
        check_value('v2轮数对照', f'{col}{rownum}', new.value('v2轮数对照', f'{metric_col}{str(source_row).replace("$", "")}'))
for rownum, item in enumerate(result['checkpoints'], 73):
    for col, value in zip('ABCD', [str(item['epoch'])+'轮', item['step'], item['loss'],
                                  '选中' if item['step'] == 6928 else '未选中']):
        # JavaScript represents integer-valued 1.0 as 1 in the category text.
        if col == 'A':
            value = f"{item['epoch']:g}轮"
        check_value('v2轮数对照', f'{col}{rownum}', value)

fields = ('step', 'segment_id', 'loss', 'gradient_norm_before_clip', 'seconds',
          'complete_tokens', 'supervised_tokens', 'peak_metal_gb', 'active_metal_gb')
for rownum, item in enumerate(training, 6):
    for col, key in zip('ABCDEFGHI', fields):
        check_value('v2续训记录', f'{col}{rownum}', item[key])
counts['training_steps_verified'] = len(training)
counts['window_formulas_verified'] = 0
for i in range(104):
    chunk = training[i*100:(i+1)*100]
    tokens = sum(x['supervised_tokens'] for x in chunk)
    lo, hi, rownum = chunk[0]['step']+5, chunk[-1]['step']+5, i+6
    expected = [chunk[-1]['step'], sum(x['loss']*x['supervised_tokens'] for x in chunk)/tokens,
                sum(x['gradient_norm_before_clip'] for x in chunk)/len(chunk),
                sum(x['seconds'] for x in chunk)/len(chunk), max(x['peak_metal_gb'] for x in chunk),
                sum(x['supervised_tokens'] for x in training[:(i+1)*100])]
    for col, value in zip('KLMNOP', expected):
        check_value('v2续训记录', f'{col}{rownum}', value)
    formulas = [f'SUMPRODUCT(C{lo}:C{hi},G{lo}:G{hi})/SUM(G{lo}:G{hi})',
                f'AVERAGE(D{lo}:D{hi})', f'AVERAGE(E{lo}:E{hi})', f'MAX(H{lo}:H{hi})', f'SUM(G$6:G{hi})']
    for col, formula in zip('LMNOP', formulas):
        check_formula('v2续训记录', f'{col}{rownum}', formula)
        counts['window_formulas_verified'] += 1

new_bindings = []
for part in new.charts:
    if hashlib.sha256(new.z.read(part)).hexdigest() not in old_chart_bytes:
        chart_xml = ET.fromstring(new.z.read(part))
        new_bindings.append(tuple(x.text.replace('$', '') for x in
            chart_xml.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/chart}f')))
expected_bindings = [("'v2轮数对照'!A32:A34", f"'v2轮数对照'!{a}32:{a}34",
                      "'v2轮数对照'!A32:A34", f"'v2轮数对照'!{b}32:{b}34") for a,b in [('B','C'),('D','E'),('F','G')]]
expected_bindings.append(("'v2轮数对照'!A73:A75", "'v2轮数对照'!C73:C75"))
expected_bindings.extend(("'v2续训记录'!K6:K109", f"'v2续训记录'!{col}6:{col}109") for col in 'LMNOP')
check(Counter(new_bindings) == Counter(expected_bindings), 'New chart source references differ')
counts['new_chart_bindings_verified'] = len(new_bindings)
for name, info in new.sheets.items():
    for ref, cell in info['cells'].items():
        if cell['value'] in {'#REF!', '#DIV/0!', '#VALUE!', '#NAME?', '#N/A', '#NUM!', '#NULL!', '#SPILL!', '#CALC!'}:
            errors.append(f'Formula error {name}!{ref}')
source_hash, staged_hash = sha(CURRENT), sha(STAGED)
check(source_hash == receipt['prior_sha256'] and staged_hash == receipt['staged_sha256'],
      'Workbook hashes differ from staging receipt')
check(receipt['report_manifest_sha256'] == sha(REPORT/'analysis-manifest.json'), 'Report source hash differs')
check(old.z.testzip() is None and new.z.testzip() is None, 'ZIP integrity failure')
out = {'utc': datetime.now(timezone.utc).isoformat(), 'status': 'PASS' if not errors else 'FAILED',
       'source_sha256': source_hash, 'staged_sha256': staged_hash, 'counts': counts,
       'error_count': len(errors), 'errors': errors[:100], 'chart_bindings': new_bindings}
(QUEUE/'epochs-workbook-preservation-check.json').write_text(json.dumps(out, ensure_ascii=False, indent=2)+'\n')
print(json.dumps(out, ensure_ascii=False))
if errors:
    raise SystemExit(1)
