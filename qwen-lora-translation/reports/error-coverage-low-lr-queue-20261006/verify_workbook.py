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
STAGED = FOLDER / '.error-coverage-low-lr-staging.xlsx'
REPORT = ROOT / 'reports/error-coverage-low-lr-20261006'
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
    for name, extent in [('LowLrCoverageDev','A4:R204'),('LowLrCoverageReg','A4:R304'),('LowLrCoverageTraining','A4:K62')]:
        check(name in new.tables and new.tables[name].attrib['ref'] == extent, 'New table extent ' + name)
    summary,config=read(REPORT/'summary.json'),read(ROOT/'configs/error_coverage_low_lr_20261006.json')
    audit=read(REPORT/'independent-audit.json')
    check(audit['status']=='PASS' and sha(Path(audit['summary']['path']))==audit['summary']['sha256'],'Scientific summary changed')
    systems=['G_parent','batch2_dpo','batch2_sft','expanded58_dpo','lower_lr58_dpo']
    for split,start in [('dev200',4),('regression300',18)]:
        data=summary['splits'][split]
        for c,metric in zip('BCD',['COMET','BLEU','chrF']):
            for i,key in enumerate(systems,start+1):value('低率难例结果',c+str(i),data['metrics'][metric][key])
            value('低率难例结果',c+str(start+6),data['comparisons'][metric]['DeepSeek10_mean'])
        for i,key in enumerate(systems,start+1):
            for c,f in zip('EFGH',['caps','empty','syntax_review_candidates','large_dynamic_repetition']):value('低率难例结果',c+str(i),data['diagnostics'][key][f])
    r=35
    for split in ['dev200','regression300']:
        for key in ['lower_lr58_dpo_minus_expanded58_dpo','lower_lr58_dpo_minus_batch2_sft','lower_lr58_dpo_minus_G_parent','lower_lr58_dpo_minus_DeepSeek10']:
            for metric in ['COMET','BLEU']:
                v=summary['splits'][split]['comparisons'][metric]['pairs'][key]
                for c,n in zip('DEF',[v['delta'],*(v['ci95'] or [None,None])]):value('低率难例结果',c+str(r),n)
                r+=1
    logs={}
    for arm,run_name in [('old',config['paired_control']['run']),('new',config['arms']['dpo']['run'])]:
        run=ROOT/run_name;logs[arm]=[json.loads(x) for x in (run/'logs/train_steps.jsonl').read_text().splitlines()]
        check(len(logs[arm])==44,'Full training updates missing')
        for i,n in enumerate([0,22,44],5):
            value('低率难例训练','S'+str(i),str(n)+'步')
            value('低率难例训练',('T' if arm=='old' else 'U')+str(i),read(run/f'outputs/valid_step_{n:04}.json')['loss'])
    for index,(a,b) in enumerate(zip(logs['old'],logs['new'])):
        r=index+5;lo=max(5,r-8)
        check(a['step']==b['step'],'Update index changed')
        vals=[a['step'],b['chosen_tokens'],a['loss'],b['loss'],a['gradient_norm_before_clip'],b['gradient_norm_before_clip'],a['seconds'],b['seconds'],a['peak_metal_gb'],b['peak_metal_gb'],a['chosen_tokens'],b['chosen_tokens']]
        for c,n in enumerate(vals,1):value('低率难例训练',column(c)+str(r),n)
        ca,cb=logs['old'][max(0,index-8):index+1],logs['new'][max(0,index-8):index+1]
        for col,n,f in [('M',sum(x['loss'] for x in ca)/len(ca),f'AVERAGE(C{lo}:C{r})'),('N',sum(x['loss'] for x in cb)/len(cb),f'AVERAGE(D{lo}:D{r})'),('O',sum(x['seconds'] for x in logs['old'][:index+1]),f'SUM(G5:G{r})'),('P',sum(x['seconds'] for x in logs['new'][:index+1]),f'SUM(H5:H{r})'),('Q',sum(x['chosen_tokens'] for x in logs['old'][:index+1]),f'SUM(K5:K{r})'),('R',sum(x['chosen_tokens'] for x in logs['new'][:index+1]),f'SUM(L5:L{r})')]:
            value('低率难例训练',col+str(r),n);formula('低率难例训练',col+str(r),f)
        value('低率难例训练','V'+str(r),b['optimized_rejected_tokens']);value('低率难例训练','W'+str(r),0)
    value('低率难例训练','W4','零基线GB，非模型')
    for split,sheet,n in [('dev200','低率难例开发逐条',200),('regression300','低率难例回归逐条',300)]:
        rows=read(REPORT/(split+'.comparison.json'));check(len(rows)==n,'Missing population')
        order=['G_parent','batch2_sft','expanded58_dpo','lower_lr58_dpo','DS_01']
        for i,row in enumerate(rows,5):
            expected=[i-4,row['source'],row['reference'],*[row['translations'][k] for k in order],row['COMET']['expanded58_dpo'],row['COMET']['lower_lr58_dpo'],None,None,None,row['COMET']['DS_01'],row['segment_id'],row['group_id'],row['module'],', '.join(k for k,v in row['checks'].items() if k in order and v['syntax_review_flags'])]
            for c,v in enumerate(expected,1):
                if c!=11:value(sheet,column(c)+str(i),v)
            if row['COMET']['lower_lr58_dpo'] is not None and row['COMET']['expanded58_dpo'] is not None:
                value(sheet,'K'+str(i),row['COMET']['lower_lr58_dpo']-row['COMET']['expanded58_dpo']);formula(sheet,'K'+str(i),f'J{i}-I{i}')
            else:value(sheet,'K'+str(i),None)
        xml=new.sheets[sheet]['xml'];dv=xml.find('s:dataValidations/s:dataValidation',NS)
        check(dv is not None and dv.attrib['sqref']==f'L5:L{n+4}','Human preference range')
        if dv is not None:check(dv.findtext('s:formula1','',NS)=='"父模型,原SFT,LR1e-6,LR5e-7,DeepSeek,并列,均需修改"','Preference labels')
        pane=xml.find('s:sheetViews/s:sheetView/s:pane',NS);check(pane is not None and pane.attrib.get('ySplit')=='4','Header panes')
    pairs=read(ROOT/config['arms']['dpo']['package']/'preference-pairs.json')
    dataset=[[i+1,r['source'],r['project_target'],r['rejected_candidate'],r['segment_id'],r['error_category'],r['review_reason'],'原44对偏好' if r['coverage_origin']=='legacy44' else '新增14对实际采样',r['chosen_target_tokens'],None,None] for i,r in enumerate(pairs)]
    check(len(dataset)==58,'Training data missing')
    for i,row in enumerate(dataset,5):
        for c,v in enumerate(row,1):value('低率难例数据',column(c)+str(i),v)
    xml=new.sheets['低率难例数据']['xml'];dv=xml.find('s:dataValidations/s:dataValidation',NS)
    check(dv is not None and dv.attrib['sqref']=='J5:J62','Dataset human review range')
    if dv is not None:check(dv.findtext('s:formula1','',NS)=='"可用,原译有问题,负例不明确,需游戏上下文"','Dataset review labels')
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
    chart_refs, empty_cache_references, chart_kinds = [], [], Counter()
    for p in extra_charts:
        x = ET.fromstring(new.z.read(p))
        kind='barChart' if x.find('.//c:barChart',cns) is not None else 'lineChart'
        chart_kinds[kind]+=1
        series = x.findall('.//c:'+kind+'/c:ser', cns)
        check(len(series) in ([2] if kind=='barChart' else [2]), 'New chart series count ' + p)
        refs = []
        for s in series:
            category=s.findtext('c:cat/c:strRef/c:f','',cns)
            check(category in ["'低率难例训练'!$A$5:$A$48", "'低率难例训练'!$S$5:$S$7"], 'Chart category range ' + category)
            check(len(s.findall('c:val/c:numRef', cns)) == 1, 'Missing bound chart values ' + p)
            for ref in s.findall('.//c:numRef', cns):
                f = ref.findtext('c:f', '', cns)
                refs.append(f)
                import re
                match = re.fullmatch(r"'?低率难例训练'?!\$(\w+)\$(\d+):\$\1\$(\d+)", f)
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
                    check(all(isinstance(new.value('低率难例训练',col+str(r)),(int,float)) for r in range(lo,hi+1)), 'Missing numerical chart source ' + f)
                    for pt in pts:
                        observed = float(pt.findtext('c:v', '', cns))
                        expected = new.value('低率难例训练', col + str(lo + int(pt.attrib['idx'])))
                        check(equal(observed, expected), 'Chart cache differs ' + f)
        chart_refs.append(refs)
        if kind=='barChart':check(set(refs)=={"'低率难例训练'!$J$5:$J$48","'低率难例训练'!$W$5:$W$48"},'Memory bars require one observation and labeled zero reference')
    check(chart_kinds==Counter({'lineChart':5,'barChart':1}),'Native chart kinds differ from five traces plus memory bars')
    expected_ranges=Counter(["'低率难例训练'!$"+c+'$'+str(lo)+':$'+c+'$'+str(hi) for cols,lo,hi in [('MN',5,48),('TU',5,7),('EF',5,48),('OP',5,48),('QR',5,48),('JW',5,48)] for c in cols])
    check(Counter(v for refs in chart_refs for v in refs)==expected_ranges,'Chart series do not match the six intended measures')
    if empty_cache_references:
        saved=read(QUEUE/'workbook-saved-render-check.json')
        check(saved['staged_sha256']==sha(STAGED) and saved['charts_rendered']==6 and saved['status']=='RENDERED_AWAITING_VISUAL_CHECK','Saved chart re-import was not executed')
    errors_in_new = [name+'!'+r.attrib['r'] for name in receipt['new_sheets'] for r in new.sheets[name]['xml'].findall('.//s:c', NS) if r.attrib.get('t') == 'e']
    check(not errors_in_new, 'Formula error cells ' + str(errors_in_new))
    result = {'status': 'FAIL' if errors else 'PASS', 'utc': datetime.now(timezone.utc).isoformat(), 'source_sha256': sha(CURRENT), 'staged_sha256': sha(STAGED), 'old_cells_and_styles_preserved': preserved, 'old_charts_preserved': len(old.charts), 'new_charts': len(extra_charts), 'chart_ranges': chart_refs, 'empty_cache_references_checked_from_cells': empty_cache_references, 'sheets': len(new.sheets), 'all_prior_manual_notes_preserved': not errors, 'new_model_translations_verified': 500, 'historical_control_translations_reused':500, 'new_manual_cells': 1116, 'training_steps_verified': 44, 'errors': errors}
    (QUEUE / 'workbook-preservation-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))
    if errors:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
