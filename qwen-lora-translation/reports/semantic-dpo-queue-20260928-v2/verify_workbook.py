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
STAGED = FOLDER / '.semantic-dpo-staging.xlsx'
REPORT = ROOT / 'reports/semantic-dpo-20260928-v2'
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
    check(len(new.charts) == len(old.charts) + 6, 'New chart count')
    for name, table in old.tables.items():
        check(name in new.tables and canonical(table) == canonical(new.tables[name]), 'Old table changed ' + name)
    for name, extent in [('SemanticDPODevReview', 'A4:V204'), ('SemanticDPORegressionReview', 'A4:V304'), ('SemanticDPOTrainingPairs','A4:Q31')]:
        check(name in new.tables and new.tables[name].attrib['ref'] == extent, 'New table extent ' + name)

    summary, config = read(REPORT/'summary.json'), read(ROOT/'configs/semantic_dpo_v2_20260928.json')
    audit=read(REPORT/'independent-audit.json')
    check(audit['status']=='PASS' and sha(Path(audit['summary']['path']))==audit['summary']['sha256'],'Scientific summary changed')
    systems=['SFT_S','G_parent','old_random_replay','old_targeted_replay','sft','dpo']
    for split,start in [('dev200',4),('regression300',17)]:
        d=summary['splits'][split]
        for c,metric in zip('BCD',['COMET','BLEU','chrF']):
            for i,key in enumerate(systems,start+1):value('语义偏好结果',c+str(i),d['metrics'][metric][key])
            value('语义偏好结果',c+str(start+7),d['comparisons'][metric]['DeepSeek10_mean'])
        for i,key in enumerate(systems,start+1):
            for c,field in zip('EFGH',['caps','empty','syntax_review_candidates','large_dynamic_repetition']):value('语义偏好结果',c+str(i),d['diagnostics'][key][field])
    r=34
    for split in ['dev200','regression300']:
        for key in ['sft','dpo']:
            for control in ['DeepSeek10','G_parent' if key=='sft' else 'sft']:
                for metric in ['COMET','BLEU']:
                    v=summary['splits'][split]['comparisons'][metric]['pairs'][key+'_minus_'+control]
                    for c,n in zip('DEF',[v['delta'],*(v['ci95'] or [None,None])]):value('语义偏好结果',c+str(r),n)
                    r+=1
    logs={}
    for arm,spec in config['arms'].items():
        run=ROOT/spec['run']
        logs[arm]=[json.loads(x) for x in (run/'logs/train_steps.jsonl').read_text().splitlines()]
        for i,n in enumerate([0,27,54],5):
            value('语义偏好训练','P'+str(i),str(n)+'步')
            value('语义偏好训练',('Q' if arm=='sft' else 'R')+str(i),read(run/f'outputs/valid_step_{n:04}.json')['loss'])
    for idx,(a,b) in enumerate(zip(logs['sft'],logs['dpo'])):
        r=idx+5
        expected=[a['step'],a['chosen_tokens'],a['loss'],b['loss'],a['gradient_norm_before_clip'],b['gradient_norm_before_clip'],a['seconds'],b['seconds'],a['peak_metal_gb'],b['peak_metal_gb']]
        for c,n in zip('ABCDEFGHIJ',expected):value('语义偏好训练',c+str(r),n)
        value('语义偏好训练','M'+str(r),a['chosen_tokens']*a['loss']);formula('语义偏好训练','M'+str(r),f'B{r}*C{r}')
        subset=logs['sft'][max(0,idx-8):idx+1]
        value('语义偏好训练','K'+str(r),sum(x['chosen_tokens']*x['loss'] for x in subset)/sum(x['chosen_tokens'] for x in subset))
        formula('语义偏好训练','K'+str(r),f'SUM(M{max(5,r-8)}:M{r})/SUM(B{max(5,r-8)}:B{r})')
        subset=logs['dpo'][max(0,idx-8):idx+1]
        value('语义偏好训练','L'+str(r),sum(x['loss'] for x in subset)/len(subset))
        formula('语义偏好训练','L'+str(r),f'AVERAGE(D{max(5,r-8)}:D{r})')
        value('语义偏好训练','N'+str(r),b['preference_margin']);value('语义偏好训练','O'+str(r),a['preference_margin'])
    fits={a:{x['segment_id']:x for x in read(ROOT/v['run']/'outputs/training-pair-fit.json')['rows']} for a,v in config['arms'].items()}
    pairs=read(ROOT/config['arms']['sft']['package']/'preference-pairs.json')
    for i,p in enumerate(pairs,5):
        a,b=fits['sft'][p['segment_id']],fits['dpo'][p['segment_id']]
        expected=[i-4,p['source'],p['project_target'],p['rejected_candidate'],p['review_reason'],p['error_category'],p['cached_metricx_raw'],None,None,p['segment_id'],p['key'],p['rollout_step'],p['candidate_index'],a['chosen_change'],a['rejected_change'],b['chosen_change'],b['rejected_change']]
        for c,v in enumerate(expected,1):value('语义偏好训练对',column(c)+str(i),v)
    pairxml=new.sheets['语义偏好训练对']['xml'];pairdv=pairxml.find('s:dataValidations/s:dataValidation',NS)
    check(pairdv is not None and pairdv.attrib['sqref']=='H5:H31','Training-pair human review range')
    for split,sheet,n in [('dev200','语义偏好开发逐条',200),('regression300','语义偏好回归逐条',300)]:
        rows=read(REPORT/(split+'.comparison.json'));check(len(rows)==n,'Full comparison population')
        order=['G_parent','SFT_S','old_random_replay','sft','old_targeted_replay','dpo','DS_01']
        for i,row in enumerate(rows,5):
            expected=[i-4,row['source'],row['reference'],*[row['translations'][k] for k in order],', '.join(k for k,v in row['checks'].items() if k in order and v['syntax_review_flags']),None,None,*[row['COMET'][k] for k in order[1:]],row['segment_id'],row['group_id'],row['module']]
            for c,v in enumerate(expected,1):value(sheet,column(c)+str(i),v)
        xml=new.sheets[sheet]['xml'];dv=xml.find('s:dataValidations/s:dataValidation',NS)
        check(dv is not None and dv.attrib['sqref']==f'L5:L{n+4}','Preference range '+sheet)
        if dv is not None:check(dv.findtext('s:formula1','',NS)=='"GRPO起点,较强SFT,旧随机回放,27条正例SFT,旧复杂回放,27对DPO,DeepSeek,并列,均需修改"','Preference options '+sheet)
        pane=xml.find('s:sheetViews/s:sheetView/s:pane',NS);check(pane is not None and pane.attrib.get('ySplit')=='4','Review frozen header '+sheet)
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
        check(len(series) in [1,2], 'New chart series count ' + p)
        refs = []
        for s in series:
            category=s.findtext('c:cat/c:strRef/c:f','',cns)
            check(category in ["'语义偏好训练'!$A$5:$A$58", "'语义偏好训练'!$P$5:$P$7"], 'Chart category range ' + category)
            check(len(s.findall('c:val/c:numRef', cns)) == 1, 'Missing bound chart values ' + p)
            for ref in s.findall('.//c:numRef', cns):
                f = ref.findtext('c:f', '', cns)
                refs.append(f)
                import re
                match = re.fullmatch(r"'?语义偏好训练'?!\$(\w+)\$(\d+):\$\1\$(\d+)", f)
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
                    check(all(isinstance(new.value('语义偏好训练',col+str(r)),(int,float)) for r in range(lo,hi+1)), 'Missing numerical chart source ' + f)
                    for pt in pts:
                        observed = float(pt.findtext('c:v', '', cns))
                        expected = new.value('语义偏好训练', col + str(lo + int(pt.attrib['idx'])))
                        check(equal(observed, expected), 'Chart cache differs ' + f)
        chart_refs.append(refs)
    expected_ranges=Counter(["'语义偏好训练'!$"+c+'$'+str(lo)+':$'+c+'$'+str(hi) for cols,lo,hi in [('KL',5,58),('QR',5,7),('EF',5,58),('IJ',5,58),('NO',5,58)] for c in cols])
    check(Counter(v for refs in chart_refs for v in refs)==expected_ranges,'Chart series do not match the six intended measures')
    if empty_cache_references:
        saved=read(QUEUE/'workbook-saved-render-check.json')
        check(saved['staged_sha256']==sha(STAGED) and saved['charts_rendered']==6 and saved['status']=='RENDERED_AWAITING_VISUAL_CHECK','Saved chart re-import was not executed')
    errors_in_new = [name+'!'+r.attrib['r'] for name in receipt['new_sheets'] for r in new.sheets[name]['xml'].findall('.//s:c', NS) if r.attrib.get('t') == 'e']
    check(not errors_in_new, 'Formula error cells ' + str(errors_in_new))
    result = {'status': 'FAIL' if errors else 'PASS', 'utc': datetime.now(timezone.utc).isoformat(), 'source_sha256': sha(CURRENT), 'staged_sha256': sha(STAGED), 'old_cells_and_styles_preserved': preserved, 'old_charts_preserved': len(old.charts), 'new_charts': len(extra_charts), 'chart_ranges': chart_refs, 'empty_cache_references_checked_from_cells': empty_cache_references, 'sheets': len(new.sheets), 'all_prior_manual_notes_preserved': not errors, 'new_model_translations_verified': 1000, 'new_manual_cells': 1054, 'training_steps_verified': 108, 'training_pairs_verified':27, 'errors': errors}
    (QUEUE / 'workbook-preservation-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))
    if errors:
        raise SystemExit(1)

if __name__ == '__main__':
    main()

