import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';
const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.generation-precision-staging.xlsx');
const names=['生成精度结果','生成精度案例','生成精度词元'],receipt=path.join(dir,'workbook-update-receipt.json');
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
if(process.argv.includes('--resize-charts')){
 const r=await read(receipt);if(r.status!=='STAGED'||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Source drift');
 const backup=path.join(dir,'chart-layout-first-stage.xlsx.bak');await fs.copyFile(staged,backup,1);
 for(const n of ['workbook-preservation-check.json','workbook-update-receipt.json','workbook-saved-render-check.json','saved-counts.png','saved-cases.png'])await fs.copyFile(path.join(dir,n),path.join(dir,'layout-first-'+n),1);
 const b=await SpreadsheetFile.importXlsx(await FileBlob.load(staged)),sh=b.worksheets.getItem(names[0]);
 sh.charts.items[0].setPosition('M4','W12');sh.charts.items[1].setPosition('M13','W19');
 await exportBounded(b,staged);await preserveOldParts();r.staged_sha256=digest(await fs.readFile(staged));r.layout_repair={utc:new Date().toISOString(),prior_stage_backup:backup,reason:'Avoid stretching charts across tall full-text rows; no values or sources changed.'};await write(receipt,r);console.log('LAYOUT_REPAIRED_ALL_CHECKS_REQUIRED');process.exit(0);
}
if(process.argv.includes('--commit')){
 const r=await read(receipt),v=await read(path.join(dir,'workbook-preservation-check.json')),i=await read(path.join(dir,'workbook-visual-check.json'));
 if(r.status!=='STAGED'||v.status!=='PASS'||i.status!=='PASS'||v.staged_sha256!==r.staged_sha256||i.staged_sha256!==r.staged_sha256||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Drift or incomplete checks');
 const backup=path.join(parent,'.backups','generation-precision-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
 await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
if(process.argv.includes('--verify-saved')){
 const r=await read(receipt);if(digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Staged drift');
 const book=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
 for(const[range,file]of [['M4:W12','saved-counts.png'],['M13:W19','saved-cases.png'],['A1:K2','saved-title.png']]){
  const img=await book.render({sheetName:names[0],range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await img.arrayBuffer()));
 }
 await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:2});console.log('SAVED_RENDER_COMPLETE');process.exit(0);
}
const sourceSHA=digest(await fs.readFile(input));
const book=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
async function render(sheetName,range,file){const b=await book.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--before')){
 await render('上下文刷新结果','A18:H26','before-summary.png');await render('上下文刷新案例','J4:K5','before-manual.png');
 await write(path.join(dir,'before-render-source.json'),{source_sha256:sourceSHA});console.log('BEFORE_RENDERED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --before, --stage, --verify-saved or --commit');
if((await read(path.join(dir,'before-render-source.json'))).source_sha256!==sourceSHA)throw Error('Source changed since review');
const science=await read(path.join(dir,'independent-audit-v2.json'));if(science.status!=='PASS'||science.full_vocabulary_vectors!==3496)throw Error('Science incomplete');
const data=await read(path.join(dir,'archive-data.json'));for(const f of data.sources)if(digest(await fs.readFile(f.path))!==f.sha256)throw Error('Source drift '+f.path);
const before={source_sha256:sourceSHA,sheets:book.worksheets.items.map(s=>s.name),charts:book.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)};
if(names.some(n=>before.sheets.includes(n)))throw Error('Already appended');await write(path.join(dir,'workbook-before.json'),before);
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:46};
function title(s,text,sub,last){s.getRange(`A1:${last}1`).merge();s.getRange('A1').values=[[text]];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:36};s.getRange(`A2:${last}2`).merge();s.getRange('A2').values=[[sub]];s.getRange('A2').format.rowHeight=42;}
function manual(s,range,dv){s.getRange(range).format.fill='#FFF2CC';s.getRange(dv).dataValidation={rule:{type:'list',values:['认可','有异议','待核对']}};}
const s=book.worksheets.add(names[0]);s.showGridLines=false;s.getRange('A1:W55').format=body;s.getRange('A:W').format.columnWidth=16;s.getRange('A:B').format.columnWidth=27;s.getRange('I:I').format.columnWidth=56;s.getRange('K:K').format.columnWidth=40;
title(s,'同一冻结模型：生成精度路径诊断','8条训练侧真实缓存；四条件强制回放。发生选词变化 ≠ 新译文质量提高。','K');
s.getRange('A4:J4').values=[data.summary_headers];s.getRange('A4:J4').format=header;s.getRange('A5:J8').values=data.summary;s.getRange('A5:J8').format.rowHeight=54;s.getRange('G5:G8').setNumberFormat('0.00%');s.getRange('I5:J8').setNumberFormat('0.000');
s.getRange('A12:K12').values=[data.metric_headers];s.getRange('A12:K12').format=header;s.getRange('A13:K44').values=data.metrics;s.getRange('A13:K44').format.rowHeight=96;s.getRange('F13:H44').setNumberFormat('0.000000');s.tables.add('A12:K44',true,'GenerationPrecisionConditions');manual(s,'J13:K44','J13:J44');s.freezePanes.freezeRows(12);
for(let r=5;r<=8;r++){
 s.getRange(`D${r}:H${r}`).formulas=[[`=COUNTIFS(B13:B44,A${r})`,`=SUMIFS(C13:C44,B13:B44,A${r})`,`=SUMIFS(D13:D44,B13:B44,A${r})`,`=F${r}/E${r}`,`=COUNTIFS(B13:B44,A${r},D13:D44,">0")`]];
}
data.notes.forEach((n,i)=>{const row=47+i;s.getRange(`A${row}:K${row}`).merge();s.getRange(`A${row}`).values=[[n]];s.getRange(`A${row}`).format.rowHeight=42;});
s.getRange('M44:N48').values=[['条件','首选翻转数'],...data.summary.map(r=>[r[0],r[5]])];s.getRange('M44:N44').format=header;
for(let i=0;i<4;i++)s.getRange(`M${45+i}:N${45+i}`).formulas=[[`=A${5+i}`,`=F${5+i}`]];
s.getRange('M51:N55').values=[['条件','有翻转条目数'],...data.summary.map(r=>[r[0],r[7]])];s.getRange('M51:N51').format=header;
for(let i=0;i<4;i++)s.getRange(`M${52+i}:N${52+i}`).formulas=[[`=A${5+i}`,`=H${5+i}`]];
for(const[range,label,start,end,max]of [['M44:N48','固定原历史下的首选翻转（每条件874词元）','M4','W12',16],['M51:N55','出现至少一次首选翻转的条目（每条件8条）','M13','W19',8]]){
 const c=s.charts.add('bar',s.getRange(range));c.title=label;c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=12;c.legend={position:'bottom'};c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:9}};c.yAxis={min:0,max,numberFormatCode:'0',numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};c.series.items[0].fill='#2D5278';c.setPosition(start,end);
}
const c=book.worksheets.add(names[1]);c.showGridLines=false;c.getRange('A1:I12').format=body;c.getRange('A:I').format.columnWidth=45;c.getRange('A:A').format.columnWidth=26;c.getRange('E:G').format.columnWidth=54;c.getRange('H:H').format.columnWidth=20;
title(c,'八条完整文本与全部条件的选词差异','原文、项目原译与已存原生译文逐字保留；仅解释强制回放结果，助手判断不是人工金标。','I');
c.getRange('A4:I4').values=[data.case_headers];c.getRange('A4:I4').format=header;c.getRange('A5:I12').values=data.cases;c.getRange('A5:I12').format.rowHeight=405;c.tables.add('A4:I12',true,'GenerationPrecisionCases');manual(c,'H5:I12','H5:H12');c.freezePanes.freezeRows(4);
const t=book.worksheets.add(names[2]);t.showGridLines=false;t.getRange('A1:L3500').format=body;t.getRange('A:L').format.columnWidth=18;t.getRange('A:B').format.columnWidth=27;t.getRange('L:L').format.columnWidth=70;
title(t,'全部3496位置：原token概率与当前首选','完整词表向量另存无损npz并经独立CPU64核查；此处保留所有位置，不只展示翻转。','L');
t.getRange('A4:L4').values=[data.token_headers];t.getRange('A4:L4').format=header;t.getRange('A5:L3500').values=data.tokens;t.getRange('A5:L3500').format.rowHeight=32;t.getRange('G5:I3500').setNumberFormat('0.000000');t.tables.add('A4:L3500',true,'GenerationPrecisionAllTokens');t.freezePanes.freezeRows(4);
book.recalculate();
for(const[sh,range,file]of [[names[0],'A1:H8','summary.png'],[names[0],'I4:J8','resources.png'],[names[0],'A12:H15','metrics.png'],[names[0],'I12:K15','notes-manual.png'],[names[0],'A47:K53','limitations.png'],[names[0],'M4:W12','counts.png'],[names[0],'M13:W19','case-counts.png'],[names[1],'B4:D5','full-cases.png'],[names[1],'E4:I5','case-interpretation.png'],[names[2],'A4:L9','tokens.png']])await render(sh,range,file);
await exportBounded(book,staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User workbook changed');await preserveOldParts();
await write(receipt,{status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),sheets:before.sheets.length+3,charts:before.charts+2,new_sheets:names,new_manual_cells:80,archive_data_sha256:digest(await fs.readFile(path.join(dir,'archive-data.json')))});console.log('STAGED_AWAITING_CHECKS');
