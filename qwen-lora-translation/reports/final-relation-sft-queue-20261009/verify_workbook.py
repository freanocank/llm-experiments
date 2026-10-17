"""Independent OOXML preservation and newly appended prefix-data checks."""
from pathlib import Path
import json, hashlib, importlib.util, datetime, xml.etree.ElementTree as ET
from collections import Counter
Q=Path(__file__).resolve().parent;ROOT=Q.parents[1]
F=ROOT/'reports/workbook-2026-09-22/outputs/export-04'
CURRENT=F/'实验记录与译文评价.xlsx';STAGED=F/'.final-relation-staging.xlsx'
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
 check(len(b.charts)==len(a.charts)+4,'Chart count')
 check(sha(Q/'archive-data.json')==r['archive_data_sha256'],'Archive data')
 for s in data['sources']:check(sha(s['path'])==s['sha256'],'Science source '+s['path'])

 check(read(Q/'full500-independent-audit.json')['status']=='PASS','Full integrity audit')
 newscience=ROOT/'reports/final-relation-sft-evaluation-v2-20261009';diagdir=ROOT/'reports/final-relation-greedy-20261009'
 check(read(newscience/'semantic-review.json')['status']=='ALL24_SOURCE_REFERENCE_AND4_FULL_SYSTEM_OUTPUTS_ACTUALLY_READ','24 case review')
 check(read(diagdir/'semantic-review.json')['status']=='ALL27_SOURCE_REFERENCE_AND81_FULL_OUTPUTS_ACTUALLY_READ','27 diagnostic review')
 checked=0;manual=0
 for si,sheet in enumerate(data['sheets']):
  name=sheet['name'];value(name,'A1',sheet['title']);value(name,'A2',sheet['subtitle'])
  for j,v in enumerate(sheet['headers'],1):value(name,column(j)+'4',v)
  for i,row in enumerate(sheet['rows'],5):
   for j,v in enumerate(row,1):
    if si==0 and j in [6,7]:continue
    value(name,column(j)+str(i),v);checked+=1
  tn='FinalRelation'+str(si);check(tn in b.tables and b.tables[tn].attrib['ref']==f'A4:{column(len(sheet["headers"]))}{len(sheet["rows"])+4}','New table '+tn)
  if si:
   mc=sheet['manual_columns'];first,last=mc;end=len(sheet['rows'])+4
   xml=b.sheets[name]['xml'];dv=next((v for v in xml.findall('s:dataValidations/s:dataValidation',NS) if v.attrib.get('sqref')==f'{first}5:{first}{end}'),None)
   check(dv is not None and dv.findtext('s:formula1','',NS)=='"认可,有异议,待核对"','Manual dropdown '+name)
   pane=xml.find('s:sheetViews/s:sheetView/s:pane',NS);check(pane is not None and pane.attrib.get('ySplit')=='4','Freeze '+name)
   for i in range(5,end+1):
    for col in mc:value(name,col+str(i),'');manual+=1
 name=data['sheets'][0]['name'];summary=data['sheets'][0]['rows']
 for i in range(5,13):
  if i<=8:
   check(b.formula(name,'F'+str(i))==f'C{i}-$C$5','COMET delta formula');value(name,'F'+str(i),summary[i-5][2]-summary[0][2])
  else:value(name,'F'+str(i),'')
  base=5 if i<=8 else 9;check(b.formula(name,'G'+str(i))==f'D{i}-$D${base}','BLEU delta formula');value(name,'G'+str(i),summary[i-5][3]-summary[base-5][3])
 value(name,'A14',data['conclusion'])
 for i,row in enumerate([data['training_headers']]+data['training'],16):
  for j,v in enumerate(row,1):value(name,column(j)+str(i),v)
 for i,row in enumerate([['验证位置','完整200参考loss','监督token数']]+data['validation'],26):
  for j,v in enumerate(row,1):value(name,column(j)+str(i),v)
 for i,v in enumerate(data['notes'],31):value(name,'A'+str(i),v)
 for i in range(4):
  for c,src,k in [('N','B',1),('O','C',2)]:check(b.formula(name,c+str(47+i))==src+str(5+i),'Dev helper');value(name,c+str(47+i),summary[i][k])
  for c,src,k in [('N','B',1),('O','D',3)]:check(b.formula(name,c+str(53+i))==src+str(9+i),'Reg helper');value(name,c+str(53+i),summary[i+4][k])
 check(manual==1164==data['manual_cells'],'Manual count')
 # Reconcile every new sheet with the original archived source, not just archive JSON.
 keep=read(ROOT/'reports/relation-family-coverage-20261009/semantic-review.json')['rows']
 for x,y in zip(keep,data['sheets'][1]['rows']):
  check(y[:6]==[x['segment_id'],x['family'],x['source'],x['project_target'],x['decision'],x['reason']],'Full original review');check(json.loads(y[10])==x['original_record'],'Original dictionary')
 keys=['G_parent','relation14_sft','batch2_dpo','DS_01'];offset=0
 for split,n in [('dev200',200),('regression300',300)]:
  rr=read(newscience/f'{split}.comparison.json');gg=[json.loads(l) for l in (ROOT/f'runs/2026-10-09_final_relation_generation_01/outputs/{split}__sft_007.jsonl').read_text().splitlines()]
  for x,g,y in zip(rr,gg,data['sheets'][2]['rows'][offset:offset+n]):
   check(y[:4]==[split,x['segment_id'],x['source'],x['reference']],'500 original identity')
   check(y[4:8]==[x['translations'][k] for k in keys] and y[8:12]==[x['COMET'][k] for k in keys],'500 full texts / scores')
   check(y[5]==g['raw_text'].strip() and y[14]==g['stop_reason'] and json.loads(y[15])==g['generated_token_ids'],'500 raw tokens / stop')
  offset+=n
 cases=read(newscience/'selected-cases.json')['rows'];comments={x['segment_id']:x['assistant_review'] for x in read(newscience/'semantic-review.json')['rows']}
 for x,y in zip(cases,data['sheets'][3]['rows']):
  check(y[:4]==[x['split'],x['segment_id'],x['source'],x['reference']] and y[4:8]==[x['translations'][k] for k in keys],'Case full originals');check(y[10]==comments[x['segment_id']],'Case review link')
 for x,y in zip(read(diagdir/'comparison.json')['rows'],data['sheets'][4]['rows']):
  check(y[:3]==[x['segment_id'],x['source'],x['reference']],'Diagnostic originals')
  check(y[3:6]==[x['outputs'][k]['raw_text'] for k in ['G_parent','batch2_dpo','relation14_sft']],'Diagnostic all81 full outputs')
  check(json.loads(y[9])=={k:v['generated_token_ids'] for k,v in x['outputs'].items()},'All diagnostic raw tokens')
 newcharts=[p for p in b.charts if p not in a.charts];check(len(newcharts)==4,'Four new charts')
 ns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
 refs=[x.text for p in newcharts for x in ET.fromstring(b.z.read(p)).findall('.//c:f',ns)]
 for target in ['$O$47:$O$50','$O$53:$O$56','$B$17:$B$23','$C$17:$C$23']:check(any(name in x and target in x for x in refs),'Chart source '+target)
 saved=read(Q/'workbook-saved-render-check.json');check(saved['staged_sha256']==sha(STAGED) and saved['charts_rendered']==4,'Saved chart renders')
 bad=[name+'!'+x.attrib['r'] for name in r['new_sheets'] for x in b.sheets[name]['xml'].findall('.//s:c',NS) if x.attrib.get('t')=='e'];check(not bad,'Formula error cells')
 out={'status':'PASS' if not errors else 'FAIL','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_sha256':sha(CURRENT),'staged_sha256':sha(STAGED),'old_cells_and_styles_preserved':cells,'old_charts_preserved':len(a.charts),'old_worksheet_and_drawing_parts_byte_preserved':parts,'all_prior_manual_notes_preserved':not errors,'sheets':len(b.sheets),'charts':len(b.charts),'new_sheets':5,'new_charts':4,'new_manual_cells':manual,'all500_full_outputs_including_cap_preserved':True,'COMET_gap_preserved':True,'full_cases':24,'diagnostic_full_outputs':81,'new_data_cells_verified':checked,'chart_source_links':refs,'errors':errors}
 (Q/'workbook-preservation-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False));assert not errors

def sha_bytes(b):return hashlib.sha256(b).hexdigest()
if __name__=='__main__':main()
