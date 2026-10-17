import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';
const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.ul-prefix-staging.xlsx');
const names=['错误前缀核查','错误前缀案例'],receipt=path.join(dir,'workbook-update-receipt.json');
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
if(process.argv.includes('--repair-views')){
 const r=await read(receipt);if(r.status!=='STAGED'||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Source drift');
 await fs.copyFile(staged,path.join(dir,'view-repair-before.xlsx.bak'),1);
 await fs.copyFile(path.join(dir,'workbook-preservation-check.json'),path.join(dir,'workbook-preservation-failure-01.json'),1);
 await fs.copyFile(receipt,path.join(dir,'workbook-receipt-before-view-repair.json'),1);
 const prior=r.staged_sha256;await preserveOldParts();r.staged_sha256=digest(await fs.readFile(staged));r.view_repair={prior_staged_sha256:prior,reason:'Export omitted bookViews; restore original unchanged view',utc:new Date().toISOString()};await write(receipt,r);console.log('ORIGINAL_BOOK_VIEW_RESTORED');process.exit(0);
}
if(process.argv.includes('--commit')){
 const r=await read(receipt),v=await read(path.join(dir,'workbook-preservation-check.json')),i=await read(path.join(dir,'workbook-visual-check.json'));
 if(r.status!=='STAGED'||v.status!=='PASS'||i.status!=='PASS'||v.staged_sha256!==r.staged_sha256||i.staged_sha256!==r.staged_sha256||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Drift or incomplete checks');
 const backup=path.join(parent,'.backups','ul-prefix-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
 await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
if(process.argv.includes('--verify-saved')){
 const r=await read(receipt);if(digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Staged drift');
 const book=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
 const img=await book.render({sheetName:names[0],range:'O4:Y21',scale:1,format:'png'});await fs.writeFile(path.join(dir,'saved-chart.png'),new Uint8Array(await img.arrayBuffer()));
 await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:1});process.exit(0);
}
const sourceSHA=digest(await fs.readFile(input));
const book=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
async function render(sheetName,range,file){const b=await book.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--before')){
 await render('梯度贡献结果','A1:H14','before-summary.png');await render('梯度贡献案例','I4:K5','before-manual.png');
 await write(path.join(dir,'before-render-source.json'),{source_sha256:sourceSHA});console.log('BEFORE_RENDERED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --before, --stage, --verify-saved or --commit');
if((await read(path.join(dir,'before-render-source.json'))).source_sha256!==sourceSHA)throw Error('Source changed since visual review');
const science=await read(path.join(dir,'independent-audit.json'));if(science.status!=='PASS'||digest(await fs.readFile(path.join(dir,'result.json')))!==science.result_sha256)throw Error('Science drift');
const data=await read(path.join(dir,'archive-data.json'));for(const f of data.sources)if(digest(await fs.readFile(f.path))!==f.sha256)throw Error('Source drift '+f.path);
const before={source_sha256:sourceSHA,sheets:book.worksheets.items.map(s=>s.name),charts:book.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)};
if(names.some(n=>before.sheets.includes(n)))throw Error('Already appended');await write(path.join(dir,'workbook-before.json'),before);
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:48};
const s=book.worksheets.add(names[0]);s.showGridLines=false;s.getRange('A1:M22').format=body;s.getRange('A:M').format.columnWidth=17;s.getRange('A:A').format.columnWidth=26;s.getRange('K:K').format.columnWidth=58;s.getRange('L:L').format.columnWidth=22;s.getRange('M:M').format.columnWidth=40;
s.getRange('A1:M1').merge();s.getRange('A1').values=[['训练负例与实际生成：错误前缀核查']];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:36};
s.getRange('A2:M2').merge();s.getRange('A2').values=[['四条完整缓存，零新生成：两处前缀不同，一处相同仍错，一条错误核心未出现。']];s.getRange('A2').format.rowHeight=34;
s.getRange('A6:M6').values=[data.result_headers];s.getRange('A6:M6').format=header;s.getRange('A7:M10').values=data.rows;s.getRange('A7:M10').format.rowHeight=115;s.getRange('C7:E10').setNumberFormat('0');
s.tables.add('A6:M10',true,'ULPrefixCoverageMetrics');s.getRange('L7:M10').format.fill='#FFF2CC';s.getRange('L7:L10').dataValidation={rule:{type:'list',values:['认可','有异议','待核对']}};
data.notes.forEach((n,i)=>{const r=13+i;s.getRange(`A${r}:M${r}`).merge();s.getRange(`A${r}`).values=[[n]];s.getRange(`A${r}`).format.rowHeight=40;});
s.getRange('O25:R28').values=data.chart;s.getRange('O25:R25').format=header;s.getRange('O:Y').format.columnWidth=15;s.getRange('P26:R28').setNumberFormat('0');
// Three present occurrences link to the observation table; absent control stays missing.
for(const[dst,src]of [[26,7],[27,8],[28,10]])s.getRange(`O${dst}:R${dst}`).formulas=[[`=B${src}`,`=C${src}`,`=D${src}`,`=E${src}`]];
const chart=s.charts.add('bar',s.getRange('O25:R28'));chart.title='错误前回答前缀的token数';chart.titleTextStyle.typeface=font;chart.titleTextStyle.fontSize=13;chart.legend={position:'bottom'};
chart.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};chart.yAxis={min:0,max:60,numberFormatCode:'0',numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};
chart.series.items.forEach((series,i)=>{series.fill=['#2D5278','#B4872A','#6B8F7A'][i];});chart.setPosition('O4','Y21');s.freezePanes.freezeRows(6);
const c=book.worksheets.add(names[1]);c.showGridLines=false;c.getRange('A1:K10').format=body;c.getRange('A:K').format.columnWidth=44;c.getRange('A:A').format.columnWidth=25;c.getRange('H:I').format.columnWidth=50;c.getRange('J:J').format.columnWidth=22;
c.getRange('A1:K1').merge();c.getRange('A1').values=[['四条完整语料及错误前缀']];c.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:36};
c.getRange('A2:K2').merge();c.getRange('A2').values=[['所有原文、原译与实际输出保留；缺少字面错误不等于整句正确，助手复核不是人工金标。']];c.getRange('A2').format.rowHeight=36;
c.getRange('A4:K4').values=[data.case_headers];c.getRange('A4:K4').format=header;c.getRange('A5:K8').values=data.case_rows;c.getRange('A5:K8').format.rowHeight=405;c.tables.add('A4:K8',true,'ULPrefixCoverageCases');
c.getRange('J5:K8').format.fill='#FFF2CC';c.getRange('J5:J8').dataValidation={rule:{type:'list',values:['认可','有异议','待核对']}};c.freezePanes.freezeRows(4);
book.recalculate();
await fs.writeFile(path.join(dir,'formula-scan.ndjson'),(await book.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}})).ndjson);
for(const[sh,range,file]of [[names[0],'A1:M2','title.png'],[names[0],'A6:H10','metrics.png'],[names[0],'I6:M10','notes-manual.png'],[names[0],'O4:Y21','chart.png'],[names[0],'A13:M17','limitations.png'],[names[1],'B4:E5','full-cases.png'],[names[1],'F4:K5','prefix-cases.png']])await render(sh,range,file);
await exportBounded(book,staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User workbook changed');await preserveOldParts();
await write(receipt,{status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),sheets:before.sheets.length+2,charts:before.charts+1,new_sheets:names,new_manual_cells:16,archive_data_sha256:digest(await fs.readFile(path.join(dir,'archive-data.json')))});console.log('STAGED_AWAITING_CHECKS');
