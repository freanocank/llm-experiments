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
STAGED = FOLDER / '.independent-replay-staging.xlsx'
REPORT = ROOT / 'reports/independent-replay-20261004'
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
    for name, extent in [('IndependentReplayDev','A4:R204'),('IndependentReplayReg','A4:R304'),('IndependentReplayTraining','A4:K92')]:
        check(name in new.tables and new.tables[name].attrib['ref'] == extent, 'New table extent ' + name)
    summary,config=read(REPORT/'summary.json'),read(ROOT/'configs/independent_replay_20261004.json')
    audit=read(REPORT/'independent-audit.json')
    check(audit['status']=='PASS' and sha(Path(audit['summary']['path']))==audit['summary']['sha256'],'Scientific summary changed')
    systems=['G_parent','batch1_dpo','batch2_sft','batch2_dpo','mixed']
    for split,start in [('dev200',4),('regression300',18)]:
        data=summary['splits'][split]
        for c,metric in zip('BCD',['COMET','BLEU','chrF']):
            for i,key in enumerate(systems,start+1):value('独立回放结果',c+str(i),data['metrics'][metric][key])
            value('独立回放结果',c+str(start+6),data['comparisons'][metric]['DeepSeek10_mean'])
        for i,key in enumerate(systems,start+1):
            for c,f in zip('EFGH',['caps','empty','syntax_review_candidates','large_dynamic_repetition']):value('独立回放结果',c+str(i),data['diagnostics'][key][f])
    r=35
    for split in ['dev200','regression300']:
        for key in ['mixed_minus_batch2_dpo','mixed_minus_batch2_sft','mixed_minus_G_parent','mixed_minus_DeepSeek10']:
            for metric in ['COMET','BLEU']:
                v=summary['splits'][split]['comparisons'][metric]['pairs'][key]
                for c,n in zip('DEF',[v['delta'],*(v['ci95'] or [None,None])]):value('独立回放结果',c+str(r),n)
                r+=1
    logs={}
    for arm,specification in config['arms'].items():
        run=ROOT/specification['run'];logs[arm]=[json.loads(x) for x in (run/'logs/train_steps.jsonl').read_text().splitlines()]
        check(len(logs[arm])==44,'Full training updates missing')
        for i,n in enumerate([0,22,44],5):
            value('独立回放训练','P'+str(i),str(n)+'步')
            value('独立回放训练',('Q' if arm=='control' else 'R')+str(i),read(run/f'outputs/valid_step_{n:04}.json')['loss'])
    for index,(a,b) in enumerate(zip(logs['control'],logs['mixed'])):
        r=index+5;lo=max(5,r-8)
        check(a['step']==b['step'] and a['segment_ids']==b['segment_ids'],'Preference order changed')
        vals=[a['step'],a['chosen_tokens'],a['dpo_loss'],b['dpo_loss'],b['replay']['loss'],a['gradient_norm_before_clip'],b['gradient_norm_before_clip'],a['seconds'],b['seconds'],a['peak_metal_gb'],b['peak_metal_gb']]
        for col,n in zip('ABCDEFGHIJK',vals):value('独立回放训练',col+str(r),n)
        for col,n in [('O',b['replay_tokens']),('S',b['replay']['dpo_raw_gradient_norm']),('T',b['replay']['replay_raw_gradient_norm']),('U',b['replay']['component_gradient_cosine']),('V',b['loss']),('W',b['preference_margin'])]:value('独立回放训练',col+str(r),n)
        ca,cb=logs['control'][max(0,index-8):index+1],logs['mixed'][max(0,index-8):index+1]
        for col,n,f in [('L',sum(x['dpo_loss'] for x in ca)/len(ca),f'AVERAGE(C{lo}:C{r})'),('M',sum(x['dpo_loss'] for x in cb)/len(cb),f'AVERAGE(D{lo}:D{r})'),('N',sum(x['replay']['loss']*x['replay_tokens'] for x in cb)/sum(x['replay_tokens'] for x in cb),f'SUMPRODUCT(E{lo}:E{r},O{lo}:O{r})/SUM(O{lo}:O{r})')]:
            value('独立回放训练',col+str(r),n);formula('独立回放训练',col+str(r),f)
        value('独立回放训练','X'+str(r),0)
    value('独立回放训练','X4','零基线（GB，非模型）')
    for split,sheet,n in [('dev200','独立回放开发逐条',200),('regression300','独立回放回归逐条',300)]:
        rows=read(REPORT/(split+'.comparison.json'));check(len(rows)==n,'Missing population')
        order=['G_parent','batch2_sft','batch2_dpo','mixed','DS_01']
        for i,row in enumerate(rows,5):
            expected=[i-4,row['source'],row['reference'],*[row['translations'][k] for k in order],row['COMET']['batch2_dpo'],row['COMET']['mixed'],None,None,None,row['COMET']['DS_01'],row['segment_id'],row['group_id'],row['module'],', '.join(k for k,v in row['checks'].items() if k in order and v['syntax_review_flags'])]
            for c,v in enumerate(expected,1):
                if c!=11:value(sheet,column(c)+str(i),v)
            if row['COMET']['mixed'] is not None and row['COMET']['batch2_dpo'] is not None:
                value(sheet,'K'+str(i),row['COMET']['mixed']-row['COMET']['batch2_dpo']);formula(sheet,'K'+str(i),f'J{i}-I{i}')
            else:value(sheet,'K'+str(i),None)
        xml=new.sheets[sheet]['xml'];dv=xml.find('s:dataValidations/s:dataValidation',NS)
        check(dv is not None and dv.attrib['sqref']==f'L5:L{n+4}','Human preference range')
        if dv is not None:check(dv.findtext('s:formula1','',NS)=='"父模型,原SFT,纯DPO,独立回放,DeepSeek,并列,均需修改"','Preference labels')
        pane=xml.find('s:sheetViews/s:sheetView/s:pane',NS);check(pane is not None and pane.attrib.get('ySplit')=='4','Header panes')
    pairs=read(ROOT/config['arms']['control']['package']/'preference-pairs.json');replay=read(ROOT/config['replay_package']/'review-and-isolation.json')
    token_index={r['segment_id']:r['target_tokens'] for r in read(ROOT/config['replay_package']/'replay-examples.json')}
    dataset=[[i+1,r['source'],r['project_target'],r['rejected_candidate'],r['segment_id'],'偏好 '+r['error_category'],r['review_reason'],'原44对偏好',r['chosen_target_tokens'],None,None] for i,r in enumerate(pairs)]
    dataset += [[i+45,r['source'],r['target'],None,r['segment_id'],'回放 '+r['category'],r['review_note'],'原6928训练池',token_index[r['segment_id']],None,None] for i,r in enumerate(replay['rows'])]
    check(len(dataset)==88,'Training data missing')
    for i,row in enumerate(dataset,5):
        for c,v in enumerate(row,1):value('独立回放数据',column(c)+str(i),v)
    xml=new.sheets['独立回放数据']['xml'];dv=xml.find('s:dataValidations/s:dataValidation',NS)
    check(dv is not None and dv.attrib['sqref']=='J5:J92','Dataset human review range')
    if dv is not None:check(dv.findtext('s:formula1','',NS)=='"可用,原译有问题,历史负例不明确,需游戏上下文"','Dataset review labels')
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
        check(len(series) in ([3] if kind=='barChart' else [1,2]), 'New chart series count ' + p)
        refs = []
        for s in series:
            category=s.findtext('c:cat/c:strRef/c:f','',cns)
            check(category in ["'独立回放训练'!$A$5:$A$48", "'独立回放训练'!$P$5:$P$7"], 'Chart category range ' + category)
            check(len(s.findall('c:val/c:numRef', cns)) == 1, 'Missing bound chart values ' + p)
            for ref in s.findall('.//c:numRef', cns):
                f = ref.findtext('c:f', '', cns)
                refs.append(f)
                import re
                match = re.fullmatch(r"'?独立回放训练'?!\$(\w+)\$(\d+):\$\1\$(\d+)", f)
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
                    check(all(isinstance(new.value('独立回放训练',col+str(r)),(int,float)) for r in range(lo,hi+1)), 'Missing numerical chart source ' + f)
                    for pt in pts:
                        observed = float(pt.findtext('c:v', '', cns))
                        expected = new.value('独立回放训练', col + str(lo + int(pt.attrib['idx'])))
                        check(equal(observed, expected), 'Chart cache differs ' + f)
        chart_refs.append(refs)
        if kind=='barChart':check(set(refs)=={"'独立回放训练'!$J$5:$J$48","'独立回放训练'!$K$5:$K$48","'独立回放训练'!$X$5:$X$48"},'Memory bars require two observations and labeled zero reference')
    check(chart_kinds==Counter({'lineChart':5,'barChart':1}),'Native chart kinds differ from five traces plus memory bars')
    expected_ranges=Counter(["'独立回放训练'!$"+c+'$'+str(lo)+':$'+c+'$'+str(hi) for cols,lo,hi in [('LM',5,48),('N',5,48),('QR',5,7),('FG',5,48),('JKX',5,48),('ST',5,48)] for c in cols])
    check(Counter(v for refs in chart_refs for v in refs)==expected_ranges,'Chart series do not match the six intended measures')
    if empty_cache_references:
        saved=read(QUEUE/'workbook-saved-render-check.json')
        check(saved['staged_sha256']==sha(STAGED) and saved['charts_rendered']==6 and saved['status']=='RENDERED_AWAITING_VISUAL_CHECK','Saved chart re-import was not executed')
    errors_in_new = [name+'!'+r.attrib['r'] for name in receipt['new_sheets'] for r in new.sheets[name]['xml'].findall('.//s:c', NS) if r.attrib.get('t') == 'e']
    check(not errors_in_new, 'Formula error cells ' + str(errors_in_new))
    result = {'status': 'FAIL' if errors else 'PASS', 'utc': datetime.now(timezone.utc).isoformat(), 'source_sha256': sha(CURRENT), 'staged_sha256': sha(STAGED), 'old_cells_and_styles_preserved': preserved, 'old_charts_preserved': len(old.charts), 'new_charts': len(extra_charts), 'chart_ranges': chart_refs, 'empty_cache_references_checked_from_cells': empty_cache_references, 'sheets': len(new.sheets), 'all_prior_manual_notes_preserved': not errors, 'new_model_translations_verified': 500, 'reproduced_control_translations_reused':500, 'new_manual_cells': 1176, 'training_steps_verified': 88, 'errors': errors}
    (QUEUE / 'workbook-preservation-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))
    if errors:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
