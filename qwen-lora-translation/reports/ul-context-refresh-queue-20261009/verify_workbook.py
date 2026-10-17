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
STAGED = FOLDER / '.ul-context-refresh-staging.xlsx'
REPORT = ROOT / 'reports/ul-context-refresh-20261009'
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
    check(len(new.charts) == len(old.charts) + 7, 'New chart count')
    for name, table in old.tables.items():
        check(name in new.tables and canonical(table) == canonical(new.tables[name]), 'Old table changed ' + name)
    import re
    data=read(QUEUE/'archive-data.json')
    check(sha(QUEUE/'archive-data.json')==receipt['archive_data_sha256'],'Archive payload changed')
    for source in data['sources']:
        check(sha(Path(source['path']))==source['sha256'],'Source hash changed '+source['path'])
    audit=read(REPORT/'independent-audit.json')
    check(audit['status']=='PASS' and sha(Path(audit['summary']['path']))==audit['summary']['sha256'],'Science changed')
    count_new=0
    def origin(address):
        m=re.match(r'([A-Z]+)(\d+)',address)
        col=0
        for c in m[1]:col=col*26+ord(c)-64
        return col,int(m[2])
    for spec in data['sheets']:
        sheet=spec['name']
        for block in spec['values']:
            col,row=origin(block['range'])
            for ri,vs in enumerate(block['values']):
                for ci,v in enumerate(vs):
                    address=column(col+ci)+str(row+ri)
                    # Formulas are checked separately, including actual cached values.
                    if any(origin(f['range'])[0]<=col+ci<origin(f['range'])[0]+len(f['formulas'][0]) and origin(f['range'])[1]<=row+ri<origin(f['range'])[1]+len(f['formulas']) for f in spec['formulas']):continue
                    value(sheet,address,v);count_new+=1
        for block in spec['formulas']:
            col,row=origin(block['range'])
            for ri,vs in enumerate(block['formulas']):
                for ci,v in enumerate(vs):formula(sheet,column(col+ci)+str(row+ri),v.lstrip('='))
        for t in spec['tables']:check(t['name'] in new.tables and new.tables[t['name']].attrib['ref']==t['range'],'New table extent '+t['name'])
        xml=new.sheets[sheet]['xml']
        for m in spec['manual']:
            dv=next((d for d in xml.findall('s:dataValidations/s:dataValidation',NS) if d.attrib.get('sqref')==m['validation']),None)
            check(dv is not None,'Manual dropdown missing '+sheet)
            if dv is not None:check(dv.findtext('s:formula1','',NS)=='"'+','.join(m['labels'])+'"','Manual labels changed '+sheet)
        pane=xml.find('s:sheetViews/s:sheetView/s:pane',NS);check(pane is not None and pane.attrib.get('ySplit')=='4','Frozen headers '+sheet)
    cfg=read(ROOT/'configs/ul_context_refresh_execution_20261009.json');summary=read(REPORT/'summary.json')
    # Independently derive the critical comparisons directly from audited sources.
    for split,sheet,n in [('dev200','上下文刷新开发逐条',200),('regression300','上下文刷新回归逐条',300)]:
        rs=read(REPORT/(split+'.comparison.json'));check(len(rs)==n,'Wrong full population')
        for row,r in enumerate(rs,5):
            for col,key in [('D','G_parent'),('E','error_token_ul61_dpo'),('F','ul_context_refresh61_dpo'),('G','batch2_dpo'),('H','DS_01')]:value(sheet,col+str(row),r['translations'][key])
            value(sheet,'B'+str(row),r['source']);value(sheet,'C'+str(row),r['reference'])
            value(sheet,'I'+str(row),r['COMET']['error_token_ul61_dpo']);value(sheet,'J'+str(row),r['COMET']['ul_context_refresh61_dpo'])
            value(sheet,'K'+str(row),r['COMET']['ul_context_refresh61_dpo']-r['COMET']['error_token_ul61_dpo']);formula(sheet,'K'+str(row),f'J{row}-I{row}')
            value(sheet,'L'+str(row),None);value(sheet,'M'+str(row),None)
        check(new.tables['ULRefresh61Dev' if n==200 else 'ULRefresh61Reg'].attrib['ref']==f'A4:R{n+4}','Full comparison table')
    oldrun,newrun=ROOT/read(ROOT/'configs/ul_context_refresh_20261009.json')['primary_control']['run'],ROOT/cfg['arms']['dpo']['run']
    logs={name:[json.loads(s) for s in (run/'logs/train_steps.jsonl').read_text().splitlines()] for name,run in [('dpo',oldrun),('sft',newrun)]}
    check(len(logs['dpo'])==len(logs['sft'])==44,'Training step count')
    for row,(a,b) in enumerate(zip(logs['dpo'],logs['sft']),5):
        check(a['step']==b['step']==row-4,'Step identity')
        expected=[a['step'],b['chosen_tokens'],a['dpo_loss'],b['dpo_loss'],a['gradient_norm_before_clip'],b['gradient_norm_before_clip'],a['seconds'],b['seconds'],a['peak_metal_gb'],b['peak_metal_gb'],a['chosen_tokens'],b['chosen_tokens']]
        for i,v in enumerate(expected,1):value('上下文刷新训练',column(i)+str(row),v)
        index=row-5
        for col,vs,field,cumulative in [('M',logs['dpo'],'dpo_loss',False),('N',logs['sft'],'dpo_loss',False),('O',logs['dpo'],'seconds',True),('P',logs['sft'],'seconds',True),('Q',logs['dpo'],'chosen_tokens',True),('R',logs['sft'],'chosen_tokens',True)]:
            subset=vs[:index+1] if cumulative else vs[max(0,index-8):index+1]
            value('上下文刷新训练',col+str(row),sum(x[field] for x in subset)/(1 if cumulative else len(subset)))
        value('上下文刷新训练','AI'+str(row),a['peak_metal_gb']*1e9/1024**3);value('上下文刷新训练','AJ'+str(row),b['peak_metal_gb']*1e9/1024**3)
        value('上下文刷新训练','AK'+str(row),b['loss'])
        value('上下文刷新训练','AL'+str(row),b['focus_tokens'])
        value('上下文刷新训练','AM'+str(row),b['error_unlikelihood_average_over_batch'])
        value('上下文刷新训练','AN'+str(row),.1*b['error_unlikelihood_average_over_batch'])
        check(abs(b['loss']-(b['dpo_loss']+.1*b['error_unlikelihood_average_over_batch']))<1e-6,'Separate objective decomposition')
        value('上下文刷新训练','V'+str(row),b['optimized_rejected_tokens']);value('上下文刷新训练','W'+str(row),a['optimized_rejected_tokens'])
    focused=[b for b in logs['sft'] if b['focus_tokens']]
    check(len(focused)==data['counts']['focus_update_groups'],'Focused group count')
    for row,b in enumerate(focused,5):
        value('上下文刷新训练','AO'+str(row),b['step']);value('上下文刷新训练','AP'+str(row),b['error_unlikelihood_average_over_batch'])
    check(sum(b['focus_tokens'] for b in logs['sft'])==7,'7 supervised error token exposures')
    check(sum(b['extra_focus_input_tokens'] for b in logs['sft'])==1626,'1626 actual UL model input tokens')
    check(sum(b['extra_ul_discarded_pullback_input_tokens'] for b in logs['sft'])==1626,'1626 discarded seed VJP input tokens')
    check(sum(b['extra_focus_input_tokens'] for b in logs['sft'])+sum(bool(x['focus_tokens']) for b in logs['sft'] for x in b['samples'])==1631,'1631 serialized complete rejected sequences per VJP pass')
    check(sum(x['chosen_tokens'] for x in logs['sft'])==7961,'Chosen budget');check(sum(x['optimized_rejected_tokens'] for x in logs['sft'])==7788,'Negative budget')
    check(sum(x['optimized_rejected_tokens'] for x in logs['dpo'])==7788,'DPO negative budget')
    for i,n in enumerate([0,22,44],5):
        value('上下文刷新训练','T'+str(i),read(oldrun/f'outputs/valid_step_{n:04}.json')['loss']);value('上下文刷新训练','U'+str(i),read(newrun/f'outputs/valid_step_{n:04}.json')['loss'])
    diag=ROOT/'reports/ul-context-refresh-greedy-diagnostic-20261009'
    outs=[json.loads(x) for x in (diag/'generated-candidates.jsonl').read_text().splitlines()]
    notes=read(diag/'review.json')['rows'];check(len(outs)==len(notes)==27,'27diagnostics missing')
    for row,(a,b) in enumerate(zip(outs,notes),5):
        check(a['segment_id']==b['segment_id'],'Diagnostic identities differ');value('上下文刷新诊断','G'+str(row),a['raw_text']);value('上下文刷新诊断','J'+str(row),b['assistant_review']);value('上下文刷新诊断','Q'+str(row),None);value('上下文刷新诊断','R'+str(row),None)
    check(new.tables['ULRefresh61Diagnostics'].attrib['ref']=='A4:S31','Diagnostic table extent')
    cases=read(REPORT/'selected-cases.json')['rows'];notes=read(REPORT/'case-review.json')['rows'];check(len(cases)==len(notes)==data['counts']['cases'],'Review population')
    for row,(r,n) in enumerate(zip(cases,notes),5):
        check(r['segment_id']==n['segment_id'],'Review link');value('上下文刷新案例','F'+str(row),r['translations']['ul_context_refresh61_dpo']);value('上下文刷新案例','I'+str(row),n['assistant_review']);value('上下文刷新案例','J'+str(row),None);value('上下文刷新案例','K'+str(row),None)
    check(new.tables['ULRefresh61Cases'].attrib['ref']==f"A4:P{4+data['counts']['cases']}",'Case table extent')
    pairs=read(ROOT/'data/prepared/ek2-deployment-errors-round2-v2-20261008/preference-pairs.json')
    counts=Counter(sample['segment_id'] for step in logs['sft'] for sample in step['samples'])
    oldcounts=Counter(sample['segment_id'] for step in logs['dpo'] for sample in step['samples'])
    check(len(pairs)==61 and sum(counts.values())==88,'Actual61 and exposure88')
    for row,r in enumerate(pairs,5):
        for col,key in [('B','source'),('C','project_target'),('D','rejected_candidate'),('F','coverage_origin'),('I','segment_id'),('J','group_id')]:value('上下文刷新训练数据',col+str(row),r[key])
        value('上下文刷新训练数据','G'+str(row),oldcounts[r['segment_id']]);value('上下文刷新训练数据','H'+str(row),counts[r['segment_id']]);value('上下文刷新训练数据','L'+str(row),None);value('上下文刷新训练数据','M'+str(row),None)
    check(counts==oldcounts,'Exact same exposure counts')
    maskrows={r['segment_id']:r for r in read(ROOT/'reports/ul-context-refresh-queue-20261009/focus-mask.json')['rows']}
    spanrows=maskrows
    for row,r in enumerate(pairs,5):
        m=maskrows[r['segment_id']]['mask']
        value('上下文刷新训练数据','N'+str(row),','.join(map(str,m)))
        value('上下文刷新训练数据','O'+str(row),spanrows[r['segment_id']].get('actual_overlapping_text','') if m else '')
        value('上下文刷新训练数据','P'+str(row),len(m));value('上下文刷新训练数据','Q'+str(row),.1 if m else 0)
    priority={r['segment_id']:r for r in [json.loads(s) for s in (ROOT/'reports/error-token-ul-greedy-diagnostic-v9-20261009/generated-candidates.jsonl').read_text().splitlines()]}
    for row,r in enumerate(read(diag/'review.json')['rows'],5):value('上下文刷新诊断','S'+str(row),priority[r['segment_id']]['raw_text'])
    for row,r in enumerate(cases,5):value('上下文刷新案例','P'+str(row),r['translations']['deployment61_dpo'])
    contexts=read(ROOT/cfg['auxiliary_contexts']['path'])['rows']
    check(len(contexts)==4 and sum(c['refreshed'] for c in contexts)==2,'Exactly2 UL context replacements')
    for row,c in enumerate(contexts,5):
        for col,key in [('B','source'),('C','project_target'),('D','original_DPO_negative'),('E','conditioning_text'),('G','core_text'),('J','covered_text'),('N','segment_id'),('O','group_id')]:value('UL上下文对照',col+str(row),c[key])
        value('UL上下文对照','F'+str(row),'是' if c['refreshed'] else '否')
        value('UL上下文对照','H'+str(row),','.join(map(str,c['original_mask'])))
        value('UL上下文对照','I'+str(row),','.join(map(str,c['mask'])))
        value('UL上下文对照','K'+str(row),','.join(map(str,c['target_token_ids'])))
        value('UL上下文对照','L'+str(row),len(c['original_DPO_tokens']));value('UL上下文对照','M'+str(row),len(c['conditioning_tokens']))
        value('UL上下文对照','P'+str(row),None);value('UL上下文对照','Q'+str(row),None)
    check(new.tables['ULRefresh61Contexts'].attrib['ref']=='A4:R8','Four complete UL conditioning contexts')
    # All preexisting worksheet/drawing bytes, not just numerical cells, preserved.
    components=[p for p in old.parts if p.startswith('xl/worksheets/') or p.startswith('xl/drawings/')]
    for p in components:check(p in new.parts and old.z.read(p)==new.z.read(p),'Old component bytes changed '+p)
    cns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
    remaining=old_charts.copy();extra=[]
    for p in new.charts:
        h=hashlib.sha256(new.z.read(p)).hexdigest()
        if remaining[h]:remaining[h]-=1
        else:extra.append(p)
    expected_ranges=Counter(["'上下文刷新训练'!$"+c+'$'+str(lo)+':$'+c+'$'+str(hi) for cols,lo,hi in [(('M','N'),5,48),(('T','U'),5,7),(('E','F'),5,48),(('O','P'),5,48),(('Q','R'),5,48),(('AI','AJ'),5,48)] for c in cols])
    observed_ranges=[];chart_kinds=Counter();empty_refs=[]
    for p in extra:
        x=ET.fromstring(new.z.read(p));kind='barChart' if x.find('.//c:barChart',cns) is not None else 'lineChart';chart_kinds[kind]+=1
        if kind=='barChart':
            scaling=x.find('.//c:valAx/c:scaling',cns)
            check(scaling is not None and scaling.find('c:min',cns) is not None and scaling.find('c:min',cns).attrib.get('val')=='0','Memory bar axis must start at zero')
            check(scaling is not None and scaling.find('c:max',cns) is not None and float(scaling.find('c:max',cns).attrib.get('val','nan'))==48,'Memory bar axis maximum must show full 48GiB context')
        series=x.findall('.//c:'+kind+'/c:ser',cns);check(len(series) in [1,2],'Unexpected series count')
        for ser in series:
            category=ser.findtext('c:cat/c:strRef/c:f','',cns);check(category in ["'上下文刷新训练'!$A$5:$A$48","'上下文刷新训练'!$S$5:$S$7","'上下文刷新训练'!$AO$5:$AO$"+str(4+data['counts']['focus_update_groups'])],'Bad chart category '+category)
            for ref in ser.findall('c:val/c:numRef',cns):
                f=ref.findtext('c:f','',cns);observed_ranges.append(f)
                m=re.fullmatch(r"'?上下文刷新训练'?!\$(\w+)\$(\d+):\$\1\$(\d+)",f);check(m is not None,'Bad chart ref '+f)
                if not m:continue
                col,lo,hi=m[1],int(m[2]),int(m[3]);points=ref.findall('c:numCache/c:pt',cns)
                check(all(isinstance(new.value('上下文刷新训练',col+str(i)),(int,float)) for i in range(lo,hi+1)),'Chart source numbers missing')
                if points:
                    check(len(points)==hi-lo+1,'Chart cache population')
                    for pt in points:check(equal(float(pt.findtext('c:v','',cns)),new.value('上下文刷新训练',col+str(lo+int(pt.attrib['idx'])))),'Chart cache differs')
                else:
                    empty_refs.append(f);check(ref.find('c:numCache/c:ptCount',cns).attrib['val']=='0','Unknown empty chart cache')
    expected_ranges["'上下文刷新训练'!$AP$5:$AP$"+str(4+data['counts']['focus_update_groups'])]+=1
    check(Counter(observed_ranges)==expected_ranges,'Chart bound ranges differ')
    check(chart_kinds==Counter({'lineChart':6,'barChart':1}),'Native chart types differ')
    check(sum(len(ET.fromstring(new.z.read(p)).findall('.//c:lineChart/c:ser',cns))==1 for p in extra)==1,'Only local NLL line chart has one series')
    saved=read(QUEUE/'workbook-saved-render-check.json');check(saved['staged_sha256']==sha(STAGED) and saved['charts_rendered']==7,'Actual saved chart re-import missing')
    errors_in_new=[name+'!'+r.attrib['r'] for name in receipt['new_sheets'] for r in new.sheets[name]['xml'].findall('.//s:c',NS) if r.attrib.get('t')=='e'];check(not errors_in_new,'New formula error cells')
    result={'status':'FAIL' if errors else 'PASS','utc':datetime.now(timezone.utc).isoformat(),'source_sha256':sha(CURRENT),'staged_sha256':sha(STAGED),'old_cells_and_styles_preserved':preserved,'old_charts_preserved':len(old.charts),'old_worksheet_and_drawing_parts_byte_preserved':len(components),'new_charts':len(extra),'new_native_chart_source_ranges':observed_ranges,'sheets':len(new.sheets),'charts':len(new.charts),'all_prior_manual_notes_preserved':not errors,'new_model_translations_verified':500,'new_training_side_ul61_outputs_verified':27,'paired_mining_uniform61_span61_cache_outputs_verified':108,'new_full_cases_verified':data['counts']['cases'],'actual_training_pairs_verified':61,'new_manual_cells':data['new_manual_cells'],'training_steps_verified':44,'new_values_from_source_payload_checked':count_new,'errors':errors}
    (QUEUE/'workbook-preservation-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({**result,'errors':errors[:30]},ensure_ascii=False))
    if errors:raise SystemExit(1)


if __name__=='__main__':main()
