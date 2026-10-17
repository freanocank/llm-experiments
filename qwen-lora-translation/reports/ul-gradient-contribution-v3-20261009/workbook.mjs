import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile, Workbook} from '@oai/artifact-tool';
import JSZip from 'jszip';

const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.ul-gradient-v3-staging.xlsx');
const report=dir;
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const names=['梯度贡献结果','梯度贡献案例'];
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
  // The two new tabs are the only intended worksheet edits. Restore the old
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
 if(r.status!=='STAGED'||v.status!=='PASS'||i.status!=='PASS'||v.staged_sha256!==r.staged_sha256||i.staged_sha256!==r.staged_sha256||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Drift or incomplete checks');
 const backup=path.join(parent,'.backups','ul-gradient-v3-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
 await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
if(process.argv.includes('--verify-saved')){
 const r=await read(receipt);if(digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Staged drift');
 const book=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
 for(const[range,file]of [['Q5:AA22','saved-ratio.png'],['Q25:AA42','saved-cosine.png']]){
  const b=await book.render({sheetName:names[0],range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));
 }
 await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:2});process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --stage, --verify-saved or --commit');
const sourceSHA=digest(await fs.readFile(input));
const science=await read(path.join(dir,'independent-audit.json'));if(science.status!=='PASS'||digest(await fs.readFile(science.summary.path))!==science.summary.sha256)throw Error('Science drift');
const data=await read(path.join(dir,'archive-data.json'));for(const f of data.sources)if(digest(await fs.readFile(f.path))!==f.sha256)throw Error('Source drift '+f.path);
const book=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
const before={source_sha256:sourceSHA,sheets:book.worksheets.items.map(s=>s.name),charts:book.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)};
if(names.some(n=>before.sheets.includes(n)))throw Error('Already appended');await write(path.join(dir,'workbook-before.json'),before);
async function render(sheetName,range,file){const b=await book.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));}
await render('错词抑制结果','A1:H11','before-summary.png');await render('错词抑制回归逐条','L4:M6','before-manual.png');
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:48};
const s=book.worksheets.add(names[0]);s.showGridLines=false;s.getRange('A1:O36').format=body;
s.getRange('A1:O1').merge();s.getRange('A1').values=[['DPO与错误词抑制：梯度贡献诊断']];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:36};
s.getRange('A2:O2').merge();s.getRange('A2').values=[['两个固定参数点；26逻辑梯度组（24新算+2复用）。零更新、零新译文、零COMET/API。']];s.getRange('A2').format.rowHeight=34;
s.getRange('A3:O3').merge();s.getRange('A3').values=[['8单条及10批次：无相反方向，合成批次偏转2.49°–13.02°；这不等于实际Adam更新或修复概率。']];s.getRange('A3').format.rowHeight=34;
s.getRange('A:O').format.columnWidth=17;s.getRange('A:B').format.columnWidth=12;s.getRange('C:C').format.columnWidth=30;s.getRange('M:M').format.columnWidth=48;s.getRange('N:N').format.columnWidth=24;s.getRange('O:O').format.columnWidth=44;
s.getRange('A6:O6').values=[data.result_headers];s.getRange('A6:O6').format=header;s.getRange('A7:O24').values=data.rows;s.getRange('A7:O24').format.rowHeight=42;
s.getRange('F7:F24').formulas=data.rows.map((_,i)=>[`=E${i+7}/D${i+7}`]);s.getRange('D7:E24').setNumberFormat('0.0000');s.getRange('F7:F24').setNumberFormat('0.00%');s.getRange('G7:H24').setNumberFormat('0.0000');s.getRange('I7:J24').setNumberFormat('0.00');s.getRange('K7:L24').setNumberFormat('0.000000');
s.tables.add('A6:O24',true,'ULGradientV3Metrics');s.getRange('N7:O24').format.fill='#FFF2CC';s.getRange('N7:N24').dataValidation={rule:{type:'list',values:['认可','有异议','待核对']}};
data.notes.forEach((note,i)=>{const r=27+i;s.getRange(`A${r}:O${r}`).merge();s.getRange(`A${r}`).values=[[note]];s.getRange(`A${r}`).format.rowHeight=48;});
s.getRange('Q49:S53').values=data.chart_item;s.getRange('Q56:S61').values=data.chart_batch;s.getRange('Q49:S49').format=header;s.getRange('Q56:S56').format=header;s.getRange('Q:AA').format.columnWidth=15;s.getRange('R50:S53').setNumberFormat('0.00%');s.getRange('R57:S61').setNumberFormat('0.000');
for(const[range,title,start,end,fmt,max]of [['Q49:S53','单条0.1UL / DPO范数比','Q5','AA22','0%',.3],['Q56:S61','批次DPO与UL余弦','Q25','AA42','0.00',.3]]){
 const c=s.charts.add('bar',s.getRange(range));c.title=title;c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.legend={position:'bottom'};
 c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};c.yAxis={min:0,max,numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};
 c.series.items.forEach((series,i)=>{series.fill=i?'#B4872A':'#2D5278';});c.setPosition(start,end);
}
s.freezePanes.freezeRows(6);
const c=book.worksheets.add(names[1]);c.showGridLines=false;c.getRange('A1:L12').format=body;c.getRange('A:L').format.columnWidth=44;c.getRange('A:A').format.columnWidth=24;c.getRange('E:G').format.columnWidth=18;c.getRange('H:H').format.columnWidth=50;c.getRange('I:J').format.columnWidth=25;
c.getRange('A1:L1').merge();c.getRange('A1').values=[['四个固定错误：梯度贡献与实际输出对照']];c.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:36};
c.getRange('A2:L2').merge();c.getRange('A2').values=[['原参考/完整负例未改写，UL44输出复用已存27条诊断；助手判断不等于人工真值。']];c.getRange('A2').format.rowHeight=36;
c.getRange('A4:L4').values=[data.case_headers];c.getRange('A4:L4').format=header;c.getRange('A5:L8').values=data.case_rows;c.getRange('A5:L8').format.rowHeight=405;c.getRange('F5:G8').setNumberFormat('0.00%');c.tables.add('A4:L8',true,'ULGradientV3Cases');
c.getRange('J5:K8').format.fill='#FFF2CC';c.getRange('J5:J8').dataValidation={rule:{type:'list',values:['认可','有异议','待核对']}};c.freezePanes.freezeRows(4);
book.recalculate();
await fs.writeFile(path.join(dir,'formula-scan.ndjson'),(await book.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}})).ndjson);
for(const[sheet,range,file]of [[names[0],'A1:O3','title.png'],[names[0],'A6:H14','metrics.png'],[names[0],'I6:O9','direction-human.png'],[names[0],'A27:O36','notes.png'],[names[0],'Q5:AA22','ratio.png'],[names[0],'Q25:AA42','cosine.png'],[names[1],'B4:D5','full-cases.png'],[names[1],'H4:K5','cases-human.png'],[names[1],'L4:L5','actual-output.png']])await render(sheet,range,file);
await exportBounded(book,staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User workbook changed');await preserveViews();
await write(receipt,{status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),sheets:before.sheets.length+2,charts:before.charts+2,new_sheets:names,new_manual_cells:44,archive_data_sha256:digest(await fs.readFile(path.join(dir,'archive-data.json')))});console.log('STAGED_AWAITING_CHECKS');
