import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile, Workbook} from '@oai/artifact-tool';
import JSZip from 'jszip';

const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.error-span-staging.xlsx');
const report=path.join(root,'reports/error-span-diagnostic-20261009');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const names=["错误片段概率诊断"];
const receipt=path.join(dir,'workbook-update-receipt.json');
if(process.argv.includes('--help-export')){
  const helpBook=Workbook.create();console.log(JSON.stringify(helpBook.help('SpreadsheetFile.exportXlsx',{include:'index,notes,examples',maxChars:3000})));process.exit(0);
}
if(process.argv.includes('--help-axis')){
  const helpBook=Workbook.create();console.log(JSON.stringify(helpBook.help('chart.axis',{include:'index,notes,examples',maxChars:4000})));process.exit(0);
}
async function exportBounded(book,target){
 const inspectMethod=book.inspect,originalInspect=book.inspect.bind(book);
 book.inspect=async request=>{
  if(!(request.maxChars===0&&String(request.kind).includes('computedStyle')&&String(request.kind).includes('workbook')))return originalInspect(request);
  const overview=await originalInspect({kind:'workbook,sheet,table,definedName,drawing',maxChars:50000,tableMaxRows:2,tableMaxCols:6,tableMaxCellChars:120});
  const chunks=[overview.ndjson],scopes=[];
  for(const name of names){
   const query={kind:'region,formula,computedStyle,thread,conditionalFormatting',sheetId:name,range:'A1:X52',maxChars:8000,tableMaxRows:8,tableMaxCols:8,tableMaxCellChars:160,options:{maxResults:100}};
   const result=await originalInspect(query);chunks.push(result.ndjson);scopes.push({sheet:name,range:query.range,truncated:result.truncated});
  }
  await write(path.join(dir,'export-inspection-scope.json'),{status:'BOUNDED_EXPORT_DIAGNOSTICS_FULL_XML_CHECK_REQUIRED',overview_truncated:overview.truncated,new_sheet_scopes:scopes,unbounded_legacy_style_dump:false,old_workbook_cells_modified:false});
  return {...overview,ndjson:chunks.join('\n'),truncated:true};
 };
 try{await(await SpreadsheetFile.exportXlsx(book)).save(target);}finally{book.inspect=inspectMethod;}
}

async function preserveViews(){
  const old=await JSZip.loadAsync(await fs.readFile(input)),next=await JSZip.loadAsync(await fs.readFile(staged));
  const get=(z,p)=>z.file(p).async('string');
  const attrs=t=>Object.fromEntries([...t.matchAll(/([\w:]+)="([^"]*)"/g)].map(m=>[m[1],m[2]]));
  async function parts(z){
    const rels=new Map([...(await get(z,'xl/_rels/workbook.xml.rels')).matchAll(/<(?:\w+:)?Relationship\b[^>]*>/g)].map(m=>{const a=attrs(m[0]);return[a.Id,path.posix.resolve('/xl',a.Target).slice(1)];}));
    return new Map([...(await get(z,'xl/workbook.xml')).matchAll(/<(?:\w+:)?sheet\b[^>]*>/g)].map(m=>{const a=attrs(m[0]);return[a.sheetId,{part:rels.get(a['r:id']),name:a.name}];}));
  }
  const a=await parts(old),b=await parts(next),pattern=/<x:bookViews\b[\s\S]*?<\/x:bookViews>/;
  const book=await get(old,'xl/workbook.xml'),nb=await get(next,'xl/workbook.xml'),view=book.match(pattern)?.[0];
  if(view)next.file('xl/workbook.xml',pattern.test(nb)?nb.replace(pattern,view):nb.replace(/(<x:workbook\b[^>]*>)/,'$1'+view));
  for(const[id,v]of a){const n=b.get(id);if(!n||v.name!==n.name)throw Error('Old sheet identity changed');
    const p=/<x:sheetViews\b[\s\S]*?<\/x:sheetViews>/,o=await get(old,v.part),t=await get(next,n.part);
    if(!p.test(o)||!p.test(t))throw Error('Missing original view');next.file(n.part,t.replace(p,o.match(p)[0]));}
  // The single new tab are the only intended worksheet edits. Restore the old
  // worksheet and drawing parts byte-for-byte, including their relationship IDs.
  // This also preserves formula escaping in old chart sources on re-export.
  const preserved=[];
  for(const p of Object.keys(old.files)){
    if(old.files[p].dir||!(p.startsWith('xl/worksheets/')||p.startsWith('xl/drawings/')))continue;
    if(!next.file(p))throw Error('Missing old component '+p);
    next.file(p,await old.file(p).async('uint8array'));preserved.push(p);
  }
  await write(path.join(dir,'legacy-components-restored.json'),{status:'RESTORED_REQUIRES_INDEPENDENT_CHECK',parts:preserved,old_source_sha256:digest(await fs.readFile(input)),utc:new Date().toISOString()});
  await fs.writeFile(staged,await next.generateAsync({type:'nodebuffer',compression:'DEFLATE',compressionOptions:{level:6}}));
}
if(process.argv.includes('--commit')){
  const r=await read(receipt),v=await read(path.join(dir,'workbook-preservation-check.json')),i=await read(path.join(dir,'workbook-visual-check.json'));
  if(r.status!=='STAGED'||v.status!=='PASS'||i.status!=='PASS'||v.staged_sha256!==r.staged_sha256||i.staged_sha256!==r.staged_sha256||v.source_sha256!==r.prior_sha256||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Files changed or checks incomplete');
  const backup=path.join(parent,'.backups','error-span-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
  await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
if(process.argv.includes('--inspect-notes')){
 const r=await read(receipt);if(digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Stage changed');
 const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
 const b=await saved.render({sheetName:names[0],range:'A16:Q20',scale:1,format:'png'});await fs.writeFile(path.join(dir,'notes-full.png'),new Uint8Array(await b.arrayBuffer()));
 console.log('FULL_MERGED_NOTES_RENDERED');process.exit(0);
}
if(process.argv.includes('--verify-saved')){
 const r=await read(receipt);if(digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Stage changed');
 const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
 for(const [range,file] of [['S14:AC32','saved-chosen.png'],['S35:AC53','saved-change.png']]){
  const b=await saved.render({sheetName:names[0],range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));
 }
 await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:2});
 console.log('SAVED_TWO_CHARTS_REIMPORTED');process.exit(0);
}
const sourceSHA=digest(await fs.readFile(input));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
if(process.argv.includes('--inspect')){
 await write(path.join(dir,'workbook-before.json'),{source_sha256:sourceSHA,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)});
 console.log('CURRENT_SOURCE_INSPECTED_PREVIOUS_SAVED_VIEWS_UNCHANGED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --inspect/--stage/--verify-saved/--commit');
const before=await read(path.join(dir,'workbook-before.json')),data=await read(path.join(dir,'archive-data.json'));
if(sourceSHA!==before.source_sha256||wb.worksheets.items.some(s=>s.name===names[0]))throw Error('Source drift or duplicate');
for(const f of data.sources)if(digest(await fs.readFile(f.path))!==f.sha256)throw Error('Source drift '+f.path);
const sh=wb.worksheets.add(names[0]),font='Helvetica Neue';sh.showGridLines=false;
const head={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:42};
sh.getRange('A1:Q53').format={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
sh.getRange('A1:Q1').merge();sh.getRange('A1').values=[['同8条训练难例：概率改善与实际修复的区别']];sh.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};
sh.getRange('A2:Q2').merge();sh.getRange('A2').values=[['平均logp越接近0，表示该模型在固定前缀下越倾向这些原有文字；不代表翻译准确率。']];sh.getRange('A2').format.rowHeight=36;
sh.getRange('A4:Q4').values=[['片段','项目原译片段','历史负例片段','G750原译','普通61原译','重复61原译','原译变化','G750负例','普通61负例','重复61负例','负例变化','负例片段性质','实际生成全文复核','条目ID','解释限制','我的判断','我的评价']];
sh.getRange('A4:Q4').format=head;sh.getRange('A5:Q12').values=data.rows;
sh.getRange('G5:G12').formulas=data.rows.map((_,i)=>[`=F${i+5}-E${i+5}`]);sh.getRange('K5:K12').formulas=data.rows.map((_,i)=>[`=J${i+5}-I${i+5}`]);
sh.getRange('A:A').format.columnWidth=16;sh.getRange('B:C').format.columnWidth=42;sh.getRange('D:K').format.columnWidth=15;
sh.getRange('L:L').format.columnWidth=30;sh.getRange('M:M').format.columnWidth=60;sh.getRange('N:N').format.columnWidth=29;sh.getRange('O:O').format.columnWidth=50;sh.getRange('P:P').format.columnWidth=24;sh.getRange('Q:Q').format.columnWidth=44;
sh.getRange('A5:Q12').format.rowHeight=150;sh.getRange('D5:K12').setNumberFormat('0.00000');
sh.tables.add('A4:Q12',true,'ErrorSpanNativeDiagnostic');sh.getRange('P5:Q12').format.fill='#FFF2CC';sh.getRange('P5:P12').dataValidation={rule:{type:'list',values:['待复核','同意','不同意','需上下文']}};
for(let i=0;i<data.notes.length;i++){const row=16+i;sh.getRange(`A${row}:Q${row}`).merge();sh.getRange(`A${row}`).values=[[data.notes[i]]];sh.getRange(`A${row}:Q${row}`).format.rowHeight=36;}
sh.getRange('A24:H24').values=[['片段','模型','整句原译logp和','片段原译logp和','其余原译logp和','整句负例logp和','片段负例logp和','其余负例logp和']];sh.getRange('A24:H24').format=head;sh.getRange('A25:H48').values=data.detail;sh.getRange('A25:H48').format.rowHeight=28;sh.getRange('C25:H48').setNumberFormat('0.00000');sh.tables.add('A24:H48',true,'ErrorSpanFullLikelihoods');
sh.getRange('S4:U4').values=[['7个明确错误片段','原译平均logp变化','错误片段平均logp变化']];sh.getRange('S4:U4').format=head;sh.getRange('S:U').format.columnWidth=26;
sh.getRange('S5:S11').values=data.helper.map(x=>[x[0]]);sh.getRange('T5:U11').formulas=data.helper.map(x=>x.slice(1));sh.getRange('T5:U11').setNumberFormat('0.00000');
for(const spec of [
 {ranges:['A4:A12','D4:D12','E4:E12','F4:F12'],title:'原译片段平均logp：三个冻结模型',from:'S14',to:'AC32',min:-5,max:0},
 {ranges:['S4:S11','T4:T11','U4:U11'],title:'重复61减普通61：7个明确错误片段',from:'S35',to:'AC53',min:-0.35,max:0.35}
]){
 const c=sh.charts.add('bar',spec.ranges.map(r=>sh.getRange(r)));c.title=spec.title;c.titleTextStyle.fontSize=13;c.titleTextStyle.typeface=font;c.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};c.yAxis={min:spec.min,max:spec.max,numberFormatCode:'0.00',numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};c.series.items.forEach((s,i)=>s.fill=['#788492','#2D5278','#B4872A'][i]);c.setPosition(spec.from,spec.to);
}
sh.freezePanes.freezeRows(4);wb.recalculate();
await fs.writeFile(path.join(dir,'workbook-inspection.ndjson'),(await wb.inspect({kind:'table',range:names[0]+'!D4:K12',include:'values,formulas',tableMaxRows:9,tableMaxCols:8,maxChars:5000})).ndjson);
await fs.writeFile(path.join(dir,'workbook-formula-scan.ndjson'),(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!',options:{useRegex:true,maxResults:20}})).ndjson);
for(const [range,file] of [['A4:G7','probabilities.png'],['L4:Q6','review.png'],['A16:H20','notes.png'],['A24:H27','details.png'],['S14:AC32','chosen.png'],['S35:AC53','change.png']]){
 const b=await wb.render({sheetName:names[0],range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));
}
await exportBounded(wb,staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User edit during stage');await preserveViews();
const result={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,sheets:before.sheets.length+1,charts:before.charts+2,new_manual_cells:16,archive_data_sha256:digest(await fs.readFile(path.join(dir,'archive-data.json')))};
await write(receipt,result);console.log(JSON.stringify(result));
