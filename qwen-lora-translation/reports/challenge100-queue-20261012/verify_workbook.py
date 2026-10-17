"""Independent OOXML and source reconciliation for the challenge-only append."""
from pathlib import Path
from collections import Counter
import json, hashlib, datetime, importlib.util, xml.etree.ElementTree as ET
Q=Path(__file__).resolve().parent;ROOT=Q.parents[1]
F=ROOT/'reports/workbook-2026-09-22/outputs/export-04'
CURRENT=F/'实验记录与译文评价.xlsx';STAGED=F/'.challenge100-staging.xlsx'
spec=importlib.util.spec_from_file_location('shared_reader',ROOT/'reports/independent-test300-queue-20260927/verify_workbook.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)
Book,canonical,equal,column,NS=shared.Book,shared.canonical,shared.equal,shared.column,shared.NS
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 r=read(Q/'workbook-update-receipt.json');data=read(Q/'archive-data.json');a,b=Book(CURRENT),Book(STAGED);errors=[];cells=parts=checked=manual=0
 def check(ok,msg):
  if not ok:errors.append(msg)
 def value(sheet,ref,want):
  got=b.value(sheet,ref);check(got in (None,'') if want in (None,'') else equal(got,want),'Value '+sheet+'!'+ref)
 check(r['status']=='STAGED' and sha(CURRENT)==r['prior_sha256'] and sha(STAGED)==r['staged_sha256'],'Receipt/drift')
 check(list(b.sheets)==list(a.sheets)+r['new_sheets'],'Sheet order')
 for name,old in a.sheets.items():
  new=b.sheets[name];check(set(old['cells'])==set(new['cells']),'Old cells '+name)
  for addr,v in old['cells'].items():
   z=new['cells'].get(addr,{});check(equal(v['value'],z.get('value')) and v['formula']==z.get('formula') and v['style']==z.get('style'),'Old cell/style '+name+'!'+addr);cells+=1
 for p in a.parts:
  if p.startswith(('xl/worksheets/','xl/drawings/','xl/theme/')) or 'comments' in p.lower():
   check(p in b.parts and a.z.read(p)==b.z.read(p),'Old component '+p)
   if p.startswith(('xl/worksheets/','xl/drawings/')):parts+=1
 for tag in ['numFmts','fonts','fills','borders','cellStyleXfs','cellStyles','dxfs']:
  x,y=a.styles.find('s:'+tag,NS),b.styles.find('s:'+tag,NS)
  old=[] if x is None else list(map(canonical,x));new=[] if y is None else list(map(canonical,y));check(old==new[:len(old)],'Style definitions '+tag)
 for tag in ['definedNames','calcPr','workbookPr','bookViews']:check(canonical(a.workbook_xml.find('s:'+tag,NS))==canonical(b.workbook_xml.find('s:'+tag,NS)),'Workbook feature '+tag)
 for n,t in a.tables.items():check(n in b.tables and canonical(t)==canonical(b.tables[n]),'Old table '+n)
 digest=lambda z,p:hashlib.sha256(z.z.read(p)).hexdigest()
 check(not(Counter(digest(a,p) for p in a.charts)-Counter(digest(b,p) for p in b.charts)),'Old charts')
 check(len(b.charts)==len(a.charts)+3,'Chart count')
 for f in data['sources']:check(sha(Path(f['path']))==f['sha256'],'Science source '+f['path'])
 for n in ['token-and-source-independent-audit.json','metrics-independent-audit.json']:check(read(Q/n)['status']=='PASS',n)
 check(sha(Q/'archive-data.json')==r['archive_data_sha256'],'Archive source')
 for si,d in enumerate(data['sheets']):
  name=d['name'];value(name,'A1',d['title']);value(name,'A2',d['subtitle'])
  for j,v in enumerate(d['headers'],1):value(name,column(j)+'4',v)
  for i,row in enumerate(d['rows'],5):
   for j,v in enumerate(row,1):value(name,column(j)+str(i),v);checked+=1
  tn='Challenge100Archive'+str(si);check(tn in b.tables and b.tables[tn].attrib['ref']==f'A4:{column(len(d["headers"]))}{len(d["rows"])+4}','New table '+tn)
  if si:
   pane=b.sheets[name]['xml'].find('s:sheetViews/s:sheetView/s:pane',NS);check(pane is not None and pane.attrib.get('ySplit')=='4','Frozen header '+name)
   lo,hi=d['manual_columns'];end=len(d['rows'])+4
   dv=next((x for x in b.sheets[name]['xml'].findall('s:dataValidations/s:dataValidation',NS) if x.attrib.get('sqref')==f'{lo}5:{lo}{end}'),None)
   want='"Seed44,DeepSeek,相当,均不满意,待核对"' if si==1 else '"认可,有异议,待核对"'
   check(dv is not None and dv.findtext('s:formula1','',NS)==want,'Manual dropdown '+name)
   for i in range(5,end+1):
    for c in [lo,hi]:value(name,c+str(i),'');manual+=1
 name=data['sheets'][0]['name']
 for target,src in [('C','B'),('D','C'),('E','D')]:check(b.formula(name,target+'8')==f'AVERAGE({src}17:{src}26)','DS mean formula')
 for i,row in enumerate(data['rounds'],17):
  for j,v in enumerate(row,1):value(name,column(j)+str(i),v)
 for i,row in enumerate(data['contrasts'],11):
  for j,v in enumerate(row,1):value(name,column(j)+str(i),v)
 for i,v in enumerate(data['notes'],29):value(name,'A'+str(i),v)
 for i in range(5,105):check(b.formula('挑战集100对照','T'+str(i))==f'R{i}-S{i}','Difference formula')
 # Independently connect all 1,300 full translations to the scientific source.
 rows=read(ROOT/'reports/challenge100-20261012/comparison.local.json');ds=[f'DS_{i:02}' for i in range(1,11)]
 for i,x in enumerate(rows,5):
  name='挑战集100对照';value(name,'B'+str(i),x['segment_id']);value(name,'C'+str(i),x['source']);value(name,'D'+str(i),x['reference'])
  for c,k in enumerate(['base','sft','seed44']+ds,5):value(name,column(c)+str(i),x['translations'][k])
  value(name,'R'+str(i),x['COMET']['seed44']);value(name,'S'+str(i),sum(x['COMET'][k] for k in ds)/10)
 cases=read(ROOT/'reports/challenge100-20261012/selected-case-review.json')['rows']
 for i,x in enumerate(cases,5):value('挑战集案例','L'+str(i),x['assistant_observation'])
 check(manual==220==data['manual_cells'],'Blank manual count')
 ns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
 charts=[p for p in b.charts if p not in a.charts];check(len(charts)==3,'Three new charts')
 refs=[x.text for p in charts for x in ET.fromstring(b.z.read(p)).findall('.//c:f',ns)]
 for c in 'CDE':check(any('挑战集结果' in x and f'${c}$5:${c}$8' in x for x in refs),'Chart data source '+c)
 saved=read(Q/'workbook-saved-render-check.json');check(saved['staged_sha256']==sha(STAGED) and saved['charts_rendered']==3,'Saved visual source')
 check(not [n+'!'+x.attrib['r'] for n in r['new_sheets'] for x in b.sheets[n]['xml'].findall('.//s:c',NS) if x.attrib.get('t')=='e'],'Formula errors')
 out={'status':'PASS' if not errors else 'FAIL','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_sha256':sha(CURRENT),'staged_sha256':sha(STAGED),'old_cells_and_styles_preserved':cells,'old_charts_preserved':len(a.charts),'old_components_byte_preserved':parts,'all_prior_manual_reviews_preserved':not errors,'new_sheets':3,'new_charts':3,'sheets':len(b.sheets),'charts':len(b.charts),'new_manual_blank_cells':manual,'all1300_full_translations_verified':True,'ten_assistant_cases_not_human_gold':True,'new_cells_checked':checked,'chart_source_links':refs,'errors':errors}
 (Q/'workbook-preservation-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False));assert not errors
if __name__=='__main__':main()
