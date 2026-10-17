"""Independent OOXML preservation and newly appended prefix-data checks."""
from pathlib import Path
import json, hashlib, importlib.util, datetime, xml.etree.ElementTree as ET
from collections import Counter
Q=Path(__file__).resolve().parent;ROOT=Q.parents[1]
F=ROOT/'reports/workbook-2026-09-22/outputs/export-04'
CURRENT=F/'实验记录与译文评价.xlsx';STAGED=F/'.ul-prefix-staging.xlsx'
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
 check(len(b.charts)==len(a.charts)+1,'Chart count')
 check(sha(Q/'archive-data.json')==r['archive_data_sha256'],'Archive data')
 for s in data['sources']:check(sha(s['path'])==s['sha256'],'Science source '+s['path'])
 audit=read(Q/'independent-audit.json');check(audit['status']=='PASS' and sha(Q/'result.json')==audit['result_sha256'],'Independent science')
 for j,h in enumerate(data['result_headers'],1):value('错误前缀核查',column(j)+'6',h)
 for i,row in enumerate(data['rows'],7):
  for j,v in enumerate(row,1):value('错误前缀核查',column(j)+str(i),v)
 for i,n in enumerate(data['notes'],13):value('错误前缀核查','A'+str(i),n)
 for i,row in enumerate(data['chart'],25):
  for j,v in enumerate(row,15):value('错误前缀核查',column(j)+str(i),v)
 for dst,src in [(26,7),(27,8),(28,10)]:
  for col,target in zip('OPQR','BCDE'):check(b.formula('错误前缀核查',f'{col}{dst}')==f'{target}{src}','Chart helper formula')
 for j,h in enumerate(data['case_headers'],1):value('错误前缀案例',column(j)+'4',h)
 for i,row in enumerate(data['case_rows'],5):
  for j,v in enumerate(row,1):value('错误前缀案例',column(j)+str(i),v)
 for name,ref in [('ULPrefixCoverageMetrics','A6:M10'),('ULPrefixCoverageCases','A4:K8')]:
  check(name in b.tables and b.tables[name].attrib['ref']==ref,'New table '+name)
 manual=0
 for name,rr,cc,dv,freeze in [('错误前缀核查',range(7,11),'LM','L7:L10',6),('错误前缀案例',range(5,9),'JK','J5:J8',4)]:
  xml=b.sheets[name]['xml'];v=next((v for v in xml.findall('s:dataValidations/s:dataValidation',NS) if v.attrib.get('sqref')==dv),None)
  check(v is not None and v.findtext('s:formula1','',NS)=='"认可,有异议,待核对"','Manual dropdown '+name)
  pane=xml.find('s:sheetViews/s:sheetView/s:pane',NS);check(pane is not None and pane.attrib.get('ySplit')==str(freeze),'Frozen header '+name)
  for i in rr:
   for c in cc:value(name,c+str(i),'');manual+=1
 check(manual==16,'Manual cells')
 newcharts=[p for p in b.charts if p not in a.charts];check(len(newcharts)==1,'One new native chart')
 ns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
 refs=[x.text for p in newcharts for x in ET.fromstring(b.z.read(p)).findall('.//c:f',ns)]
 for col in 'PQR':check(any('错误前缀核查' in x and f'${col}$26:${col}$28' in x for x in refs),'Chart range '+col)
 out={'status':'PASS' if not errors else 'FAIL','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_sha256':sha(CURRENT),'staged_sha256':sha(STAGED),
  'old_cells_and_styles_preserved':cells,'old_charts_preserved':len(a.charts),'old_worksheet_and_drawing_parts_byte_preserved':parts,
  'all_prior_manual_notes_preserved':not errors,'sheets':len(b.sheets),'charts':len(b.charts),'new_sheets':2,'new_charts':1,'new_manual_cells':manual,
  'full_cases':4,'prefix_observations':4,'chart_source_links':refs,'errors':errors}
 (Q/'workbook-preservation-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False));assert not errors
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
if __name__=='__main__':main()
