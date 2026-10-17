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
STAGED = FOLDER / '.replay-pilot-staging.xlsx'
REPORT = ROOT / 'reports/replay-pilot-20260927'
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
    check(len(new.charts) == len(old.charts) + 4, 'New chart count')
    for name, table in old.tables.items():
        check(name in new.tables and canonical(table) == canonical(new.tables[name]), 'Old table changed ' + name)
    for name, extent in [('ReplayDevReview', 'A4:R204'), ('ReplayRegressionReview', 'A4:R304')]:
        check(name in new.tables and new.tables[name].attrib['ref'] == extent, 'New table extent ' + name)

    summary, config = read(REPORT / 'summary.json'), read(ROOT / 'configs/replay_pilot_20260927.json')
    audit = read(REPORT / 'independent-audit.json')
    check(audit['status'] == 'PASS' and sha(Path(audit['summary_file']['path'])) == audit['summary_file']['sha256'], 'Scientific audit is stale')
    locals_ = ['SFT_S', 'G_parent', 'random_matched', 'targeted']
    for split, start in [('dev200', 4), ('regression300', 15)]:
        d = summary['splits'][split]
        for c, m in zip('BCD', ('COMET', 'BLEU', 'chrF')):
            for i, arm in enumerate(locals_, start + 1):
                value('变量回放结果', c + str(i), d['metrics'][m][arm])
            value('变量回放结果', c + str(start + 5), d['comparisons'][m]['DeepSeek10_mean'])
            expected = d['comparisons'][m]['pairs']['targeted_minus_random_matched']['delta']
            value('变量回放结果', c + str(start + 6), expected if expected is not None else '')
            formula('变量回放结果', c + str(start + 6), f'IF(COUNT({c}{start+3}:{c}{start+4})=2,{c}{start+4}-{c}{start+3},"")')
        for i, arm in enumerate(locals_, start + 1):
            for c, key in zip('EFG', ('caps', 'empty', 'syntax_review_candidates')):
                value('变量回放结果', c + str(i), d['diagnostics'][arm][key])
    r = 26
    for split in ('dev200', 'regression300'):
        for metric in ('COMET', 'BLEU', 'chrF'):
            p = summary['splits'][split]['comparisons'][metric]['pairs']['targeted_minus_random_matched']
            for col, v in zip('CDE', [p['delta'], *(p['ci95'] or [None, None])]):
                value('变量回放结果', col + str(r), v)
            r += 1

    logs = {}
    for arm in config['arms']:
        run = ROOT / config['arms'][arm]['run']
        logs[arm] = [json.loads(s) for s in (run / 'logs/train_steps.jsonl').read_text().splitlines()]
        for i, n in enumerate((0, 128, 256), 5):
            v = read(run / f'outputs/valid_step_{n:04}.json')['loss']
            value('变量回放训练', ('Q' if arm == 'random_matched' else 'R') + str(i), v)
            value('变量回放训练', 'P' + str(i), n)
    for index, (a, b) in enumerate(zip(logs['random_matched'], logs['targeted'])):
        r = index + 5
        check(a['step'] == b['step'] and a['supervised_tokens'] == b['supervised_tokens'], 'Training pair differs')
        expected = [a['step'], a['supervised_tokens'], a['loss'], b['loss'], a['gradient_norm_before_clip'], b['gradient_norm_before_clip'], a['seconds'], b['seconds'], a['peak_metal_gb'], b['peak_metal_gb']]
        for c, v in zip('ABCDEFGHIJ', expected):
            value('变量回放训练', c + str(r), v)
        for c, loss_col, arm in [('M', 'C', 'random_matched'), ('N', 'D', 'targeted')]:
            value('变量回放训练', c + str(r), a['supervised_tokens'] * logs[arm][index]['loss'])
            formula('变量回放训练', c + str(r), f'B{r}*{loss_col}{r}')
        start = max(5, r - 31)
        for c, weighted, arm in [('K', 'M', 'random_matched'), ('L', 'N', 'targeted')]:
            subset = logs[arm][max(0, index - 31):index + 1]
            mean = sum(v['supervised_tokens'] * v['loss'] for v in subset) / sum(v['supervised_tokens'] for v in subset)
            value('变量回放训练', c + str(r), mean)
            formula('变量回放训练', c + str(r), f'SUM({weighted}{start}:{weighted}{r})/SUM(B{start}:B{r})')

    for split, sheet, count in [('dev200', '变量回放开发逐条', 200), ('regression300', '变量回放回归逐条', 300)]:
        rows = read(REPORT / (split + '.comparison.json'))
        check(len(rows) == count, 'Review population size ' + split)
        for i, row in enumerate(rows, 5):
            dmean = sum(row['COMET'][f'DS_{j:02}'] for j in range(1, 11)) / 10
            a, b = row['COMET']['random_matched'], row['COMET']['targeted']
            delta = b - a if a is not None and b is not None else ''
            expected = [i-4, row['source'], row['reference'], row['translations']['G_parent'], row['translations']['random_matched'], row['translations']['targeted'], row['translations']['SFT_S'], row['translations']['DS_01'], None, None, a, b, delta, ', '.join(k for k, v in row['checks'].items() if v['syntax_review_flags']), row['segment_id'], row['group_id'], dmean, row['module']]
            for c, v in enumerate(expected, 1):
                value(sheet, column(c) + str(i), v)
            formula(sheet, 'M' + str(i), f'IF(COUNT(K{i}:L{i})=2,L{i}-K{i},"")')
        xml = new.sheets[sheet]['xml']
        dv = xml.find('s:dataValidations/s:dataValidation', NS)
        check(dv is not None and dv.attrib.get('sqref') == f'I5:I{count+4}', 'Preference validation range ' + sheet)
        if dv is not None:
            check(dv.findtext('s:formula1', '', NS) == '"未回放GRPO,随机回放,复杂回放,原SFT,DeepSeek,并列,均需修改"', 'Preference choices ' + sheet)
        pane = xml.find('s:sheetViews/s:sheetView/s:pane', NS)
        check(pane is not None and pane.attrib.get('ySplit') == '4', 'Frozen review header ' + sheet)

    # New chart caches must correspond to the actual bound worksheet cells.
    cns = {'c': 'http://schemas.openxmlformats.org/drawingml/2006/chart'}
    extra_charts = []
    remaining = old_charts.copy()
    for p in new.charts:
        digest = hashlib.sha256(new.z.read(p)).hexdigest()
        if remaining[digest]:
            remaining[digest] -= 1
        else:
            extra_charts.append(p)
    chart_refs, empty_cache_references = [], []
    for p in extra_charts:
        x = ET.fromstring(new.z.read(p))
        series = x.findall('.//c:lineChart/c:ser', cns)
        check(len(series) == 2, 'New chart series count ' + p)
        refs = []
        for s in series:
            category=s.findtext('c:cat/c:strRef/c:f','',cns)
            check(category in ["'变量回放训练'!$A$5:$A$260", "'变量回放训练'!$P$5:$P$7"], 'Chart category range ' + category)
            check(len(s.findall('c:val/c:numRef', cns)) == 1, 'Missing bound chart values ' + p)
            for ref in s.findall('.//c:numRef', cns):
                f = ref.findtext('c:f', '', cns)
                refs.append(f)
                import re
                match = re.fullmatch(r"'?变量回放训练'?!\$(\w+)\$(\d+):\$\1\$(\d+)", f)
                check(match is not None, 'Unexpected chart range ' + f)
                if match:
                    col, lo, hi = match.group(1), int(match.group(2)), int(match.group(3))
                    pts = ref.findall('c:numCache/c:pt', cns)
                    # Artifact export stores source-cell references with zero-point
                    # caches. Validate the bound cells; then require actual saved-
                    # workbook re-import renders before accepting this export.
                    if pts:
                        check(len(pts) == hi-lo+1, 'Chart population count ' + f)
                    else:
                        empty_cache_references.append(f)
                        check(ref.find('c:numCache/c:ptCount',cns).attrib['val']=='0', 'Unexpected empty chart cache ' + f)
                    check(all(isinstance(new.value('变量回放训练',col+str(r)),(int,float)) for r in range(lo,hi+1)), 'Missing numerical chart source ' + f)
                    for pt in pts:
                        observed = float(pt.findtext('c:v', '', cns))
                        expected = new.value('变量回放训练', col + str(lo + int(pt.attrib['idx'])))
                        check(equal(observed, expected), 'Chart cache differs ' + f)
        chart_refs.append(refs)
    expected_ranges=Counter(["'变量回放训练'!$"+c+'$'+str(lo)+':$'+c+'$'+str(hi) for cols,lo,hi in [('KL',5,260),('QR',5,7),('EF',5,260),('IJ',5,260)] for c in cols])
    check(Counter(v for refs in chart_refs for v in refs)==expected_ranges,'Chart series do not match the four intended measures')
    if empty_cache_references:
        saved=read(QUEUE/'workbook-saved-render-check.json')
        check(saved['staged_sha256']==sha(STAGED) and saved['charts_rendered']==4 and saved['status']=='RENDERED_AWAITING_VISUAL_CHECK','Saved chart re-import was not executed')
    errors_in_new = [name+'!'+r.attrib['r'] for name in receipt['new_sheets'] for r in new.sheets[name]['xml'].findall('.//s:c', NS) if r.attrib.get('t') == 'e']
    check(not errors_in_new, 'Formula error cells ' + str(errors_in_new))
    result = {'status': 'FAIL' if errors else 'PASS', 'utc': datetime.now(timezone.utc).isoformat(), 'source_sha256': sha(CURRENT), 'staged_sha256': sha(STAGED), 'old_cells_and_styles_preserved': preserved, 'old_charts_preserved': len(old.charts), 'new_charts': len(extra_charts), 'chart_ranges': chart_refs, 'empty_cache_references_checked_from_cells': empty_cache_references, 'sheets': len(new.sheets), 'all_prior_manual_notes_preserved': not errors, 'new_model_translations_verified': 1000, 'new_manual_cells': 1000, 'training_steps_verified': 512, 'errors': errors}
    (QUEUE / 'workbook-preservation-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))
    if errors:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
