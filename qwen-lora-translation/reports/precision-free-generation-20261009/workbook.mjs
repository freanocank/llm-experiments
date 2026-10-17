import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';
const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.precision-free-staging.xlsx');
const names=['精度全文结果','精度全文对照','精度全文明细'],receipt=path.join(dir,'workbook-update-receipt.json');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
async function exportBounded(book,target){
 const inspectMethod=book.inspect,original=book.inspect.bind(book);
 book.inspect=async request=>{
  if(!(request.maxChars===0&&String(request.kind).includes('computedStyle')&&String(request.kind).includes('workbook')))return original(request);
  const overview=await original({kind:'workbook,sheet,table,definedName,drawing',maxChars:50000,tableMaxRows:2,tableMaxCols:6,tableMaxCellChars:120});
  const chunks=[overview.ndjson];
  for(const name of names)chunks.push((await original({kind:'region,formula,computedStyle,thread,conditionalFormatting',sheetId:name,range:'A1:Y30',maxChars:8000,tableMaxRows:6,tableMaxCols:8,tableMaxCellChars:160,options:{maxResults:100}})).ndjson);
  await write(path.join(dir,'export-inspection-scope.json'),{status:'BOUNDED_DIAGNOSTICS_FULL_XML_CHECK_REQUIRED',new_sheets:names});
  return {...overview,ndjson:chunks.join('\n'),truncated:true};
 };
 try{await(await SpreadsheetFile.exportXlsx(book)).save(target);}finally{book.inspect=inspectMethod;}
}
async function preserveOldParts(){
 const a=await JSZip.loadAsync(await fs.readFile(input)),b=await JSZip.loadAsync(await fs.readFile(staged)),preserved=[];
 const oldbook=await a.file('xl/workbook.xml').async('string'),newbook=await b.file('xl/workbook.xml').async('string'),p=/<x:bookViews\b[\s\S]*?<\/x:bookViews>/;
 if(oldbook.match(p))b.file('xl/workbook.xml',p.test(newbook)?newbook.replace(p,oldbook.match(p)[0]):newbook.replace(/(<x:workbook\b[^>]*>)/,'$1'+oldbook.match(p)[0]));
 for(const n of Object.keys(a.files)){
  if(a.files[n].dir||!n.startsWith('xl/worksheets/')&&!n.startsWith('xl/drawings/'))continue;
  if(!b.file(n))throw Error('Missing old part '+n);
  b.file(n,await a.file(n).async('uint8array'));preserved.push(n);
 }
 await write(path.join(dir,'legacy-components-restored.json'),{status:'RESTORED_REQUIRES_INDEPENDENT_CHECK',parts:preserved,source_sha256:digest(await fs.readFile(input))});
 await fs.writeFile(staged,await b.generateAsync({type:'nodebuffer',compression:'DEFLATE',compressionOptions:{level:6}}));
}
if(process.argv.includes('--commit')){
 const r=await read(receipt),v=await read(path.join(dir,'workbook-preservation-check.json')),i=await read(path.join(dir,'workbook-visual-check.json'));
 if(r.status!=='STAGED'||v.status!=='PASS'||i.status!=='PASS'||v.staged_sha256!==r.staged_sha256||i.staged_sha256!==r.staged_sha256||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Drift or incomplete checks');
 const backup=path.join(parent,'.backups','precision-free-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
 await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
if(process.argv.includes('--verify-saved')){
 const r=await read(receipt);if(digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Staged drift');
 const book=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
 for(const[range,file]of [['N4:X12','saved-counts.png'],['N14:X22','saved-screen.png'],['A1:L2','saved-title.png']]){
  const img=await book.render({sheetName:names[0],range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await img.arrayBuffer()));
 }
 await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:2});console.log('SAVED_RENDER_COMPLETE');process.exit(0);
}

const sourceSHA=digest(await fs.readFile(input));
const book=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
async function render(sheetName,range,file){const b=await book.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--before')){
 await render('生成精度结果','A4:H8','before-summary.png');await render('生成精度案例','H4:I5','before-manual.png');
 await write(path.join(dir,'before-render-source.json'),{source_sha256:sourceSHA});console.log('BEFORE_RENDERED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --before, --stage, --verify-saved or --commit');
if((await read(path.join(dir,'before-render-source.json'))).source_sha256!==sourceSHA)throw Error('Source changed since review');
const science=await read(path.join(dir,'independent-token-audit.json')),decision=await read(path.join(dir,'decision-after-review.json'));
if(science.status!=='PASS_FULL_TOKENS_SEMANTIC_REVIEW_PENDING'||science.new_outputs!==81||decision.status!=='NO_CONDITION_PASSES_PREREGISTERED_SCREEN')throw Error('Science/review incomplete');
const data=await read(path.join(dir,'archive-data.json'));for(const f of data.sources)if(digest(await fs.readFile(f.path))!==f.sha256)throw Error('Source drift '+f.path);
const before={source_sha256:sourceSHA,sheets:book.worksheets.items.map(s=>s.name),charts:book.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)};
if(names.some(n=>before.sheets.includes(n)))throw Error('Already appended');await write(path.join(dir,'workbook-before.json'),before);
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:46};
function title(s,text,sub,last){s.getRange(`A1:${last}1`).merge();s.getRange('A1').values=[[text]];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:36};s.getRange(`A2:${last}2`).merge();s.getRange('A2').values=[[sub]];s.getRange('A2').format.rowHeight=42;}
function manual(s,range,dv){s.getRange(range).format.fill='#FFF2CC';s.getRange(dv).dataValidation={rule:{type:'list',values:['认可','有异议','待核对']}};}
const s=book.worksheets.add(names[0]);s.showGridLines=false;s.getRange('A1:X40').format=body;s.getRange('A:X').format.columnWidth=16;s.getRange('A:A').format.columnWidth=27;s.getRange('L:L').format.columnWidth=23;s.getRange('A1:X40').format.rowHeight=36;
title(s,'同27条完整生成：精度设置未通过筛选','81条新译文＋27条旧缓存；零训练更新／零COMET／零API。改变译文不等于改善质量。','L');
s.getRange('A4:L4').values=[data.summary_headers];s.getRange('A4:L4').format=header;s.getRange('A5:L8').values=data.summary;s.getRange('A5:L8').format.rowHeight=58;s.getRange('K5:K8').setNumberFormat('0.000');s.tables.add('A4:L8',true,'PrecisionFreeSummary');s.freezePanes.freezeRows(4);
data.notes.forEach((n,i)=>{const r=11+i;s.getRange(`A${r}:L${r}`).merge();s.getRange(`A${r}`).values=[[n]];s.getRange(`A${r}`).format.rowHeight=52;});
s.getRange('N26:O30').values=[['条件','全文改变数'],...data.summary.map(r=>[r[0],r[2]])];s.getRange('N26:O26').format=header;
for(let i=0;i<4;i++)s.getRange(`N${27+i}:O${27+i}`).formulas=[[`=A${5+i}`,`=C${5+i}`]];
s.getRange('N33:P36').values=[['替代条件','新修复目标（共5）','退化控制（共3）'],...data.summary.slice(1).map(r=>[r[0],r[6],r[8]])];s.getRange('N33:P33').format=header;
for(let i=0;i<3;i++)s.getRange(`N${34+i}:P${34+i}`).formulas=[[`=A${6+i}`,`=G${6+i}`,`=I${6+i}`]];
for(const[range,label,start,end,max]of [['N26:O30','改变的完整译文数（27条；不是质量提升数）','N4','X12',27],['N33:P36','五个目标与三个控制：助手逐条复核，非金标','N14','X22',5]]){
 const c=s.charts.add('bar',s.getRange(range));c.title=label;c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=12;c.legend={position:'bottom'};c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:9}};c.yAxis={min:0,max,numberFormatCode:'0',numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};c.series.items[0].fill='#2D5278';if(c.series.items[1])c.series.items[1].fill='#B26A3A';c.setPosition(start,end);
}
const c=book.worksheets.add(names[1]);c.showGridLines=false;c.getRange('A1:K31').format=body;c.getRange('A:K').format.columnWidth=50;c.getRange('A:A').format.columnWidth=27;c.getRange('B:B').format.columnWidth=62;c.getRange('H:H').format.columnWidth=58;c.getRange('I:J').format.columnWidth=20;
title(c,'27条原文、项目译文与四条件完整生成','所有108条输出逐字保存；黄色列供人工评价。项目原译未改写，助手复核不是人工金标。','K');
c.getRange('A4:K4').values=[data.case_headers];c.getRange('A4:K4').format=header;c.getRange('A5:K31').values=data.cases;c.getRange('A5:K31').format.rowHeight=405;c.tables.add('A4:K31',true,'PrecisionFreeFullCases');manual(c,'J5:K31','J5:J31');c.freezePanes.freezeRows(4);
const t=book.worksheets.add(names[2]);t.showGridLines=false;t.getRange('A1:L112').format=body;t.getRange('A:L').format.columnWidth=20;t.getRange('A:B').format.columnWidth=27;t.getRange('C:C').format.columnWidth=55;t.getRange('G:G').format.columnWidth=60;t.getRange('J:J').format.columnWidth=58;t.getRange('L:L').format.columnWidth=45;
title(t,'108条输出：原始词元、停止原因与逐条评价','27条原生缓存＋81条新生成；FP32两设置27条逐token一致。此页全量保留，无删条。','L');
t.getRange('A4:L4').values=[data.output_headers];t.getRange('A4:L4').format=header;t.getRange('A5:L112').values=data.outputs;t.getRange('A5:L112').format.rowHeight=405;t.getRange('H5:H112').setNumberFormat('0.000');t.tables.add('A4:L112',true,'PrecisionFreeRawOutputs');manual(t,'K5:L112','K5:K112');t.freezePanes.freezeRows(4);
book.recalculate();
if(!process.argv.includes('--export-only'))for(const[sh,range,file]of [[names[0],'A1:F8','summary-left.png'],[names[0],'G4:L8','summary-right.png'],[names[0],'A11:L18','limitations.png'],[names[0],'N4:X12','counts.png'],[names[0],'N14:X22','screen.png'],[names[1],'B4:D5','source-and-cache.png'],[names[1],'E4:G5','new-outputs.png'],[names[1],'H4:K5','case-review-manual.png'],[names[2],'A4:C5','raw-full.png'],[names[2],'D4:I5','raw-tokens.png'],[names[2],'J4:L5','raw-review-manual.png']])await render(sh,range,file);
await exportBounded(book,staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User workbook changed');await preserveOldParts();
await write(receipt,{status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),sheets:before.sheets.length+3,charts:before.charts+2,new_sheets:names,new_manual_cells:270,archive_data_sha256:digest(await fs.readFile(path.join(dir,'archive-data.json')))});console.log('STAGED_AWAITING_CHECKS');
