"""Independent OOXML preservation and newly appended prefix-data checks."""
from pathlib import Path
import json, hashlib, importlib.util, datetime, xml.etree.ElementTree as ET
from collections import Counter
Q=Path(__file__).resolve().parent;ROOT=Q.parents[1]
F=ROOT/'reports/workbook-2026-09-22/outputs/export-04'
CURRENT=F/'实验记录与译文评价.xlsx';STAGED=F/'.precision-free-staging.xlsx'
spec=importlib.util.spec_from_file_location('shared_xml_reader',ROOT/'reports/independent-test300-queue-20260927/verify_workbook.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
Book,canonical,equal,column,NS=shared.Book,shared.canonical,shared.equal,shared.column,shared.NS
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 r=read(Q/'workbook-update-receipt.json');data=read(Q/'archive-data.json');a,b=Book(CURRENT),Book(STAGED);errors=[];cells=0;parts=0
 def check(ok,msg):
  if not ok:errors.append(msg)
 def value(sheet,ref,want):
  v=b.value(sheet,ref);check((v in [None,'']) if want in [None,''] else equal(v,want),f'Value {sheet}!{ref}')
 check(r['status']=='STAGED' and sha(CURRENT)==r['prior_sha256'] and sha(STAGED)==r['staged_sha256'],'Receipt/drift')
 check(list(b.sheets)==list(a.sheets)+r['new_sheets'],'Sheet topology')
 for name,old in a.sheets.items():
  new=b.sheets[name];check(set(old['cells'])==set(new['cells']),'Old cell population '+name)
  for addr,v in old['cells'].items():
   z=new['cells'].get(addr,{})
   check(equal(v['value'],z.get('value')) and v['formula']==z.get('formula') and v['style']==z.get('style'),'Old cell/style '+name+'!'+addr);cells+=1
 for part in a.parts:
  if part.startswith(('xl/worksheets/','xl/drawings/','xl/theme/')) or 'comments' in part.lower():
   check(part in b.parts and a.z.read(part)==b.z.read(part),'Old part '+part)
   if part.startswith(('xl/worksheets/','xl/drawings/')):parts+=1
 for tag in ['numFmts','fonts','fills','borders','cellStyleXfs','cellStyles','dxfs']:
  x,y=a.styles.find('s:'+tag,NS),b.styles.find('s:'+tag,NS)
  old=[] if x is None else list(map(canonical,x));new=[] if y is None else list(map(canonical,y))
  check(old==new[:len(old)],'Old style definitions '+tag)
 for tag in ['definedNames','calcPr','workbookPr','bookViews']:
  check(canonical(a.workbook_xml.find('s:'+tag,NS))==canonical(b.workbook_xml.find('s:'+tag,NS)),'Workbook feature '+tag)
 for n,t in a.tables.items():check(n in b.tables and canonical(t)==canonical(b.tables[n]),'Old table '+n)
 check(not(Counter(sha_bytes(a.z.read(p)) for p in a.charts)-Counter(sha_bytes(b.z.read(p)) for p in b.charts)),'Old chart contents')
 check(len(b.charts)==len(a.charts)+2,'Chart count')
 check(sha(Q/'archive-data.json')==r['archive_data_sha256'],'Archive data')
 for s in data['sources']:check(sha(s['path'])==s['sha256'],'Science source '+s['path'])

 audit=read(Q/'independent-token-audit.json');check(audit['status']=='PASS_FULL_TOKENS_SEMANTIC_REVIEW_PENDING' and audit['new_outputs']==81,'Independent tokens')
 review=read(Q/'semantic-review.json');decision=read(Q/'decision-after-review.json');comparison=read(Q/'comparison.json')['rows'];plan=read(Q/'plan.json')
 check(review['status']=='ALL27_SOURCE_REFERENCE_AND108_FULL_OUTPUTS_ACTUALLY_READ' and len(review['rows'])==27,'Full semantic read')
 check(decision['status']=='NO_CONDITION_PASSES_PREREGISTERED_SCREEN','Fixed screen')
 for key,sheet,start in [('summary_headers','精度全文结果',4),('case_headers','精度全文对照',4),('output_headers','精度全文明细',4)]:
  for j,v in enumerate(data[key],1):value(sheet,column(j)+str(start),v)
 checked=0
 for key,sheet,start in [('summary','精度全文结果',5),('cases','精度全文对照',5),('outputs','精度全文明细',5)]:
  for i,row in enumerate(data[key],start):
   for j,v in enumerate(row,1):value(sheet,column(j)+str(i),v);checked+=1
 for i,n in enumerate(data['notes'],11):value('精度全文结果','A'+str(i),n)
 for i in range(4):
  for c,src,index in [('N','A',0),('O','C',2)]:
   check(b.formula('精度全文结果',c+str(27+i))==src+str(5+i),'Changed helper formula');value('精度全文结果',c+str(27+i),data['summary'][i][index])
 for i in range(3):
  for c,src,index in [('N','A',0),('O','G',6),('P','I',8)]:
   check(b.formula('精度全文结果',c+str(34+i))==src+str(6+i),'Screen helper formula');value('精度全文结果',c+str(34+i),data['summary'][i+1][index])
 for name,ref in [('PrecisionFreeSummary','A4:L8'),('PrecisionFreeFullCases','A4:K31'),('PrecisionFreeRawOutputs','A4:L112')]:check(name in b.tables and b.tables[name].attrib['ref']==ref,'New table '+name)
 manual=0
 for name,rr,cc,dv in [('精度全文对照',range(5,32),'JK','J5:J31'),('精度全文明细',range(5,113),'KL','K5:K112')]:
  xml=b.sheets[name]['xml'];v=next((v for v in xml.findall('s:dataValidations/s:dataValidation',NS) if v.attrib.get('sqref')==dv),None)
  check(v is not None and v.findtext('s:formula1','',NS)=='"认可,有异议,待核对"','Manual dropdown '+name)
  pane=xml.find('s:sheetViews/s:sheetView/s:pane',NS);check(pane is not None and pane.attrib.get('ySplit')=='4','Frozen header '+name)
  for i in rr:
   for c in cc:value(name,c+str(i),'');manual+=1
 check(manual==270,'Manual count')
 # Check every archived full output and raw token array against the actual jsonl, including the unchanged old cache.
 keys=[c['key'] for c in plan['conditions']]
 raw={k:{x['segment_id']:x for x in [__import__('json').loads(l) for l in (Path(plan['baseline_cache']) if k==plan['cached_condition_key'] else Q/k/'generated-candidates.jsonl').read_text().splitlines() if l]} for k in keys}
 all_sources=read(Q/'inputs.json')['prompts'];source_by_id={x['segment_id']:x for x in all_sources}
 for i,row in enumerate(comparison):
  sid=row['segment_id'];full=data['cases'][i];check(full[:3]==[sid,row['source'],row['reference']],'Originals '+sid)
  inp=source_by_id[sid];check(row['source']==inp['source'] and row['reference']==inp['project_target'],'Input originals '+sid)
  for j,k in enumerate(keys):
   actual=raw[k][sid];out=data['outputs'][4*i+j]
   check(row['outputs'][k]==actual,'Comparison raw link '+sid+' '+k)
   check(full[3+j]==actual['raw_text'] and out[2]==actual['raw_text'],'Complete text '+sid+' '+k)
   check(out[3:6]==[actual['output_tokens'],actual['stop_reason'],actual['stop_token_id']],'Stop/length '+sid+' '+k)
   check(json.loads(out[6])==actual['generated_token_ids'] and len(actual['generated_token_ids'])==actual['output_tokens'],'Raw tokens '+sid+' '+k)
   check(out[8]==review['rows'][i]['conditions'][k] and out[9]==review['rows'][i]['assistant_review'],'Review links '+sid+' '+k)
 for ci,k in enumerate(keys):
  expected_changed=sum(raw[k][r['segment_id']]['raw_text']!=raw[plan['cached_condition_key']][r['segment_id']]['raw_text'] for r in comparison)
  repairs=sum(x['conditions'][k]=='target_fixed_with_residual_defects' for x in review['rows']);kept=sum(x['conditions'][k]=='control_preserved' for x in review['rows']);lost=sum(x['conditions'][k]=='control_regressed' for x in review['rows'])
  check(data['summary'][ci][2]==expected_changed,'Changed count '+k);check(data['summary'][ci][6:9]==[repairs,kept,lost],'Screen counts '+k)
  check(expected_changed in [0,16] and repairs<2,'Prerecorded screen cannot pass '+k)
 newcharts=[p for p in b.charts if p not in a.charts];check(len(newcharts)==2,'Two new native charts')
 ns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
 refs=[x.text for p in newcharts for x in ET.fromstring(b.z.read(p)).findall('.//c:f',ns)]
 for target in ['$O$27:$O$30','$O$34:$O$36','$P$34:$P$36']:check(any('精度全文结果' in x and target in x for x in refs),'Chart series source '+target)
 saved=read(Q/'workbook-saved-render-check.json');check(saved['staged_sha256']==sha(STAGED) and saved['charts_rendered']==2,'Saved chart render incomplete')
 bad=[name+'!'+x.attrib['r'] for name in r['new_sheets'] for x in b.sheets[name]['xml'].findall('.//s:c',NS) if x.attrib.get('t')=='e'];check(not bad,'Formula error cells')
 out={'status':'PASS' if not errors else 'FAIL','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_sha256':sha(CURRENT),'staged_sha256':sha(STAGED),'old_cells_and_styles_preserved':cells,'old_charts_preserved':len(a.charts),'old_worksheet_and_drawing_parts_byte_preserved':parts,'all_prior_manual_notes_preserved':not errors,'sheets':len(b.sheets),'charts':len(b.charts),'new_sheets':3,'new_charts':2,'new_manual_cells':manual,'full_cases':27,'full_outputs':108,'new_data_cells_verified':checked,'chart_source_links':refs,'errors':errors}
 (Q/'workbook-preservation-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False));assert not errors

def sha_bytes(b):return hashlib.sha256(b).hexdigest()
if __name__=='__main__':main()
