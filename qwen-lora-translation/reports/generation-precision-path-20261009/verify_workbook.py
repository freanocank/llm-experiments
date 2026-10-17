"""Independent OOXML preservation and newly appended prefix-data checks."""
from pathlib import Path
import json, hashlib, importlib.util, datetime, xml.etree.ElementTree as ET
from collections import Counter
Q=Path(__file__).resolve().parent;ROOT=Q.parents[1]
F=ROOT/'reports/workbook-2026-09-22/outputs/export-04'
CURRENT=F/'实验记录与译文评价.xlsx';STAGED=F/'.generation-precision-staging.xlsx'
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
 audit=read(Q/'independent-audit-v2.json');check(audit['status']=='PASS' and audit['full_vocabulary_vectors']==3496,'Independent science')
 for key,sheet,start in [('summary_headers','生成精度结果',4),('metric_headers','生成精度结果',12),('case_headers','生成精度案例',4),('token_headers','生成精度词元',4)]:
  for j,v in enumerate(data[key],1):value(sheet,column(j)+str(start),v)
 checked=0
 for key,sheet,start in [('summary','生成精度结果',5),('metrics','生成精度结果',13),('cases','生成精度案例',5),('tokens','生成精度词元',5)]:
  for i,row in enumerate(data[key],start):
   for j,v in enumerate(row,1):value(sheet,column(j)+str(i),v);checked+=1
 for i,n in enumerate(data['notes'],47):value('生成精度结果','A'+str(i),n)
 for i in range(5,9):
  expected=[f'COUNTIFS(B13:B44,A{i})',f'SUMIFS(C13:C44,B13:B44,A{i})',f'SUMIFS(D13:D44,B13:B44,A{i})',f'F{i}/E{i}',f'COUNTIFS(B13:B44,A{i},D13:D44,">0")']
  for col,formula in zip('DEFGH',expected):check(b.formula('生成精度结果',col+str(i))==formula,'Summary formula '+col+str(i))
  for row,col in [(i+40,'F'),(i+47,'H')]:
   value('生成精度结果','M'+str(row),data['summary'][i-5][0]);value('生成精度结果','N'+str(row),data['summary'][i-5][5 if col=='F' else 7]);check(b.formula('生成精度结果','N'+str(row))==col+str(i),'Chart helper formula')
 for name,ref in [('GenerationPrecisionConditions','A12:K44'),('GenerationPrecisionCases','A4:I12'),('GenerationPrecisionAllTokens','A4:L3500')]:check(name in b.tables and b.tables[name].attrib['ref']==ref,'New table '+name)
 manual=0
 for name,rr,cc,dv,freeze in [('生成精度结果',range(13,45),'JK','J13:J44',12),('生成精度案例',range(5,13),'HI','H5:H12',4)]:
  xml=b.sheets[name]['xml'];v=next((v for v in xml.findall('s:dataValidations/s:dataValidation',NS) if v.attrib.get('sqref')==dv),None)
  check(v is not None and v.findtext('s:formula1','',NS)=='"认可,有异议,待核对"','Manual dropdown '+name)
  pane=xml.find('s:sheetViews/s:sheetView/s:pane',NS);check(pane is not None and pane.attrib.get('ySplit')==str(freeze),'Frozen header '+name)
  for i in rr:
   for c in cc:value(name,c+str(i),'');manual+=1
 check(manual==80,'Manual count')
 # Reconstruct rows from independently audited saved per-token records, not payload alone.
 expected=[]
 for condition in read(Q/'plan.json')['conditions']:
  for case in read(Q/'inputs.json')['rows']:
   x=read(Q/condition['key']/(case['segment_id']+'.json'))
   for z in x['positions']:expected.append([case['segment_id'],condition['key'],z['position'],z['captured_token_id'],z['argmax_token_id'],z['captured_token_rank'],z['captured_token_logp'],z['argmax_logp'],z['top2_logit_margin'],z['captured_argmax_matches'],z['position']==len(x['positions'])-1,x['vectors']['path']])
 check(len(expected)==3496 and expected==data['tokens'],'All position metrics match actual saved vectors audit')
 newcharts=[p for p in b.charts if p not in a.charts];check(len(newcharts)==2,'Two new native charts')
 ns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
 refs=[x.text for p in newcharts for x in ET.fromstring(b.z.read(p)).findall('.//c:f',ns)]
 for row in [45,52]:check(any('生成精度结果' in x and f'$N${row}:$N${row+3}' in x for x in refs),'Chart series source '+str(row))
 saved=read(Q/'workbook-saved-render-check.json');check(saved['staged_sha256']==sha(STAGED) and saved['charts_rendered']==2,'Saved chart render incomplete')
 bad=[name+'!'+x.attrib['r'] for name in r['new_sheets'] for x in b.sheets[name]['xml'].findall('.//s:c',NS) if x.attrib.get('t')=='e'];check(not bad,'Formula error cells')
 out={'status':'PASS' if not errors else 'FAIL','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_sha256':sha(CURRENT),'staged_sha256':sha(STAGED),'old_cells_and_styles_preserved':cells,'old_charts_preserved':len(a.charts),'old_worksheet_and_drawing_parts_byte_preserved':parts,'all_prior_manual_notes_preserved':not errors,'sheets':len(b.sheets),'charts':len(b.charts),'new_sheets':3,'new_charts':2,'new_manual_cells':manual,'full_cases':8,'condition_rows':32,'full_token_records':3496,'new_data_cells_verified':checked,'chart_source_links':refs,'errors':errors}
 (Q/'workbook-preservation-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False));assert not errors
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
if __name__=='__main__':main()
