import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';
const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.final-relation-staging.xlsx');
const names=['最后一轮结果','最后一轮数据','最后一轮500对照','最后一轮案例','最后一轮27诊断'],receipt=path.join(dir,'workbook-update-receipt.json');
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
 const backup=path.join(parent,'.backups','final-relation-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
 await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
const dataPath=path.join(dir,'archive-data.json');
const sourceSHA=digest(await fs.readFile(input));
const book=await SpreadsheetFile.importXlsx(await FileBlob.load(process.argv.includes('--verify-saved')?staged:input));
async function render(sheetName,range,file){const blob=await book.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await blob.arrayBuffer()));}
if(process.argv.includes('--before')){
 await render('精度全文结果','A4:F8','before-summary.png');await render('精度全文对照','H4:K5','before-manual.png');
 await write(path.join(dir,'before-render-source.json'),{source_sha256:sourceSHA});console.log('BEFORE_RENDERED');process.exit(0);
}
if(process.argv.includes('--verify-saved')){
 const r=await read(receipt);if(digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Staged drift');
 const views=[[names[0],'A1:H12','saved-results.png'],[names[0],'A16:H30','saved-training.png'],[names[0],'N4:X12','saved-comet.png'],[names[0],'N14:X22','saved-bleu.png'],[names[0],'N25:X33','saved-loss.png'],[names[0],'N35:X43','saved-gradient.png'],[names[1],'A4:D5','saved-data-originals.png'],[names[1],'E4:H5','saved-data-review.png'],[names[2],'B4:F5','saved-translations.png'],[names[2],'G4:N5','saved-scores-manual.png'],[names[3],'C4:F5','saved-case-originals.png'],[names[3],'G4:L5','saved-case-review.png'],[names[4],'B4:E5','saved-diagnostic-originals.png'],[names[4],'F4:I5','saved-diagnostic-review.png']];
 for(const [name,range,file]of views)await render(name,range,file);
 await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:4,views:views.map(x=>x[2])});console.log('SAVED_RENDER_COMPLETE');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --before, --stage, --verify-saved or --commit');
if((await read(path.join(dir,'before-render-source.json'))).source_sha256!==sourceSHA)throw Error('Source changed since review');
if((await read(path.join(dir,'full500-independent-audit.json'))).status!=='PASS')throw Error('Science audit missing');
const data=await read(dataPath);for(const f of data.sources)if(digest(await fs.readFile(f.path))!==f.sha256)throw Error('Source drift '+f.path);
if(data.review_complete!==true)throw Error('Review incomplete');
const before={source_sha256:sourceSHA,sheets:book.worksheets.items.map(s=>s.name),charts:book.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)};
if(names.some(n=>before.sheets.includes(n)))throw Error('Already appended');await write(path.join(dir,'workbook-before.json'),before);
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:42};
function col(n){let s='';for(;n;n=Math.floor((n-1)/26))s=String.fromCharCode(65+(n-1)%26)+s;return s;}
function title(s,text,sub,last){s.getRange(`A1:${last}1`).merge();s.getRange('A1').values=[[text]];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:34};s.getRange(`A2:${last}2`).merge();s.getRange('A2').values=[[sub]];s.getRange('A2').format.rowHeight=44;}
for(let i=0;i<data.sheets.length;i++){
 const d=data.sheets[i],s=book.worksheets.add(d.name),last=col(d.headers.length),end=4+d.rows.length;
 s.showGridLines=false;s.getRange(`A1:${last}${Math.max(end,44)}`).format=body;
 d.widths.forEach((w,j)=>s.getRange(`${col(j+1)}:${col(j+1)}`).format.columnWidth=w);
 title(s,d.title,d.subtitle,last);s.getRange(`A4:${last}4`).values=[d.headers];s.getRange(`A4:${last}4`).format=header;
 s.getRange(`A5:${last}${end}`).values=d.rows;s.getRange(`A5:${last}${end}`).format.rowHeight=i===0?34:405;
 s.tables.add(`A4:${last}${end}`,true,'FinalRelation'+i);
 if(i>0)s.freezePanes.freezeRows(4);
 for(const [c,fmt] of Object.entries(d.formats||{}))s.getRange(`${c}5:${c}${end}`).setNumberFormat(fmt);
 if(d.manual_columns){s.getRange(`${d.manual_columns[0]}5:${d.manual_columns[1]}${end}`).format.fill='#FFF2CC';s.getRange(`${d.manual_columns[0]}5:${d.manual_columns[0]}${end}`).dataValidation={rule:{type:'list',values:['认可','有异议','待核对']}};}
}
const s=book.worksheets.getItem(names[0]);s.getRange('I1:X56').format=body;s.getRange('I:X').format.columnWidth=14;s.getRange('A1:X56').format.rowHeight=30;s.getRange('A1').format.rowHeight=34;s.getRange('A2').format.rowHeight=44;s.getRange('A5:H12').format.rowHeight=52;s.getRange('A4:H4').format=header;
for(let r=5;r<=8;r++){s.getRange(`F${r}:G${r}`).formulas=[[`=C${r}-$C$5`,`=D${r}-$D$5`]];}
for(let r=9;r<=12;r++)s.getRange(`G${r}`).formulas=[[`=D${r}-$D$9`]];
s.getRange('F5:F12').setNumberFormat('0.000000');s.getRange('G5:G12').setNumberFormat('0.0000');
s.getRange('A14:H14').merge();s.getRange('A14').values=[[data.conclusion]];s.getRange('A14').format.rowHeight=66;
s.getRange('A16:G16').values=[data.training_headers];s.getRange('A16:G16').format=header;s.getRange('A17:G23').values=data.training;s.getRange('B17:G23').setNumberFormat('0.0000');s.getRange('A17:A23').setNumberFormat('0');s.getRange('D17:D23').setNumberFormat('0');s.getRange('G17:G23').setNumberFormat('0.0E+00');
s.getRange('A26:C28').values=[['验证位置','完整200参考loss','监督token数'],...data.validation];s.getRange('A26:C26').format=header;s.getRange('B27:B28').setNumberFormat('0.000000');s.getRange('C27:C28').setNumberFormat('0');
data.notes.forEach((text,i)=>{const r=31+i;s.getRange(`A${r}:H${r}`).merge();s.getRange(`A${r}`).values=[[text]];s.getRange(`A${r}`).format.rowHeight=44;});
s.getRange('N46:O46').values=[['系统','开发COMET']];s.getRange('N52:O52').values=[['系统','回归BLEU']];
for(let i=0;i<4;i++){s.getRange(`N${47+i}:O${47+i}`).formulas=[[`=B${5+i}`,`=C${5+i}`]];s.getRange(`N${53+i}:O${53+i}`).formulas=[[`=B${9+i}`,`=D${9+i}`]];}
const charts=[['bar',[s.getRange('N46:O50')],'开发200条 COMET','N4','X12',0,1,'0.00'],['bar',[s.getRange('N52:O56')],'已暴露300条 BLEU','N14','X22',0,60,'0'],['line',[s.getRange('A16:B23')],'训练损失（每步两条不同原译）','N25','X33',0,null,'0.00'],['line',[s.getRange('A16:A23'),s.getRange('C16:C23')],'裁剪前梯度范数','N35','X43',0,null,'0.0']];
for(const[type,ranges,label,from,to,min,max,fmt]of charts){const ch=s.charts.add(type,ranges.length===1?ranges[0]:ranges);ch.title=label;ch.titleTextStyle.typeface=font;ch.titleTextStyle.fontSize=12;ch.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};ch.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};ch.yAxis={min,...(max!==null?{max}:{}),numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};ch.series.items[0].fill='#2D5278';if(type==='line')ch.series.items[0].line={fill:'#2D5278',style:'solid',width:2};ch.setPosition(from,to);}
book.recalculate();
await write(path.join(dir,'new-summary-inspection.json'),await book.inspect({kind:'table',range:'最后一轮结果!A4:H12',include:'values,formulas',maxChars:5000,tableMaxRows:9,tableMaxCols:8}));
await exportBounded(book,staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User workbook changed');await preserveOldParts();
await write(receipt,{status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),sheets:before.sheets.length+5,charts:before.charts+4,new_sheets:names,new_manual_cells:data.manual_cells,archive_data_sha256:digest(await fs.readFile(dataPath))});console.log('STAGED_AWAITING_CHECKS');
