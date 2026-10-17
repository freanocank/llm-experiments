import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';
const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.challenge100-staging.xlsx');
const names=['挑战集结果','挑战集100对照','挑战集案例'],receipt=path.join(dir,'workbook-update-receipt.json');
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
 const backup=path.join(parent,'.backups','challenge100-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
 await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
const dataPath=path.join(dir,'archive-data.json');
const sourceSHA=digest(await fs.readFile(input));
const book=await SpreadsheetFile.importXlsx(await FileBlob.load(process.argv.includes('--verify-saved')?staged:input));
async function render(sheetName,range,file){const blob=await book.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await blob.arrayBuffer()));}
if(process.argv.includes('--before')){
 await render('最后一轮结果','A4:H8','before-summary.png');await render('最后一轮案例','K4:L5','before-manual.png');
 await write(path.join(dir,'before-render-source.json'),{source_sha256:sourceSHA});console.log('BEFORE_RENDERED');process.exit(0);
}
if(process.argv.includes('--verify-saved')){
 const r=await read(receipt);if(digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Staged drift');
 const views=[['挑战集结果','A1:H13','saved-summary.png'],['挑战集结果','A15:E26','saved-rounds.png'],['挑战集结果','A29:H35','saved-limits.png'],['挑战集结果','J4:U12','saved-comet.png'],['挑战集结果','J15:U23','saved-bleu.png'],['挑战集结果','J26:U34','saved-chrf.png'],['挑战集100对照','C4:G5','saved-translations.png'],['挑战集100对照','R4:V5','saved-manual.png'],['挑战集案例','D4:I5','saved-case-texts.png'],['挑战集案例','J4:N5','saved-case-observations.png']];
 for(const [name,range,file]of views)await render(name,range,file);
 await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:3,views:views.map(x=>x[2])});console.log('SAVED_RENDER_COMPLETE');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --before, --stage, --verify-saved or --commit');
if((await read(path.join(dir,'before-render-source.json'))).source_sha256!==sourceSHA)throw Error('Source changed since review');
for(const n of ['token-and-source-independent-audit.json','metrics-independent-audit.json'])if((await read(path.join(dir,n))).status!=='PASS')throw Error('Science audit missing');
const data=await read(dataPath);for(const f of data.sources)if(digest(await fs.readFile(f.path))!==f.sha256)throw Error('Source drift '+f.path);
const before={source_sha256:sourceSHA,sheets:book.worksheets.items.map(s=>s.name),charts:book.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)};
if(names.some(n=>before.sheets.includes(n)))throw Error('Already appended');await write(path.join(dir,'workbook-before.json'),before);
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:42};
function col(n){let s='';for(;n;n=Math.floor((n-1)/26))s=String.fromCharCode(65+(n-1)%26)+s;return s;}
for(let i=0;i<data.sheets.length;i++){
 const d=data.sheets[i],s=book.worksheets.add(d.name),last=col(d.headers.length),end=4+d.rows.length;
 s.showGridLines=false;s.getRange(`A1:${last}${Math.max(end,40)}`).format=body;
 d.widths.forEach((w,j)=>s.getRange(`${col(j+1)}:${col(j+1)}`).format.columnWidth=w);
 s.getRange(`A1:${last}1`).merge();s.getRange('A1').values=[[d.title]];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:34};
 s.getRange(`A2:${last}2`).merge();s.getRange('A2').values=[[d.subtitle]];s.getRange('A2').format.rowHeight=54;
 s.getRange(`A4:${last}4`).values=[d.headers];s.getRange(`A4:${last}4`).format=header;
 s.getRange(`A5:${last}${end}`).values=d.rows;s.getRange(`A5:${last}${end}`).format.rowHeight=i===0?36:405;
 s.tables.add(`A4:${last}${end}`,true,'Challenge100Archive'+i);s.freezePanes.freezeRows(4);
 for(const [c,fmt] of Object.entries(d.formats||{}))s.getRange(`${c}5:${c}${end}`).setNumberFormat(fmt);
 if(d.manual_columns){s.getRange(`${d.manual_columns[0]}5:${d.manual_columns[1]}${end}`).format.fill='#FFF2CC';s.getRange(`${d.manual_columns[0]}5:${d.manual_columns[0]}${end}`).dataValidation={rule:{type:'list',values:i===1?['Seed44','DeepSeek','相当','均不满意','待核对']:['认可','有异议','待核对']}};}
 if(i===1)for(let r=5;r<=end;r++)s.getRange(`T${r}`).formulas=[[`=R${r}-S${r}`]];
}
const s=book.worksheets.getItem(names[0]);s.getRange('F1:U38').format=body;s.getRange('F:U').format.columnWidth=14;s.getRange('A1:U38').format.rowHeight=32;s.getRange('A1').format.rowHeight=34;s.getRange('A2').format.rowHeight=54;s.getRange('A4:E4').format=header;
// Main table DS10 row is computed from the ten immutable per-round inputs.
for(const [target,source]of [['C','B'],['D','C'],['E','D']])s.getRange(`${target}8`).formulas=[[`=AVERAGE(${source}17:${source}26)`]];
s.getRange('A10:D10').values=[['Seed44减DS10','差值','95%区间下界','95%区间上界']];s.getRange('A10:D10').format=header;s.getRange('A11:D13').values=data.contrasts;s.getRange('B11:D13').setNumberFormat('+0.00000;-0.00000;0.00000');
s.getRange('A16:D16').values=[['DeepSeek轮次','COMET','BLEU','chrF']];s.getRange('A16:D16').format=header;s.getRange('A17:D26').values=data.rounds;s.getRange('B17:B26').setNumberFormat('0.00000');s.getRange('C17:D26').setNumberFormat('0.00');
data.notes.forEach((text,i)=>{const r=29+i;s.getRange(`A${r}:H${r}`).merge();s.getRange(`A${r}`).values=[[text]];s.getRange(`A${r}`).format.rowHeight=66;});
for(const [m,src,from,to,max,fmt]of [['COMET','C','J4','U12',1,'0.00'],['BLEU','D','J15','U23',100,'0'],['chrF','E','J26','U34',100,'0']]){
 const chart=s.charts.add('bar',[s.getRange('A4:A8'),s.getRange(`${src}4:${src}8`)]);chart.title='挑战100 · '+m;chart.titleTextStyle.typeface=font;chart.titleTextStyle.fontSize=12;chart.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};chart.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};chart.yAxis={min:0,max,numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};chart.series.items[0].fill='#2D5278';chart.setPosition(from,to);
}
book.recalculate();await write(path.join(dir,'new-summary-inspection.json'),await book.inspect({kind:'table',range:'挑战集结果!A4:E8',include:'values,formulas',maxChars:4000,tableMaxRows:5,tableMaxCols:5}));
await exportBounded(book,staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User workbook changed');await preserveOldParts();
await write(receipt,{status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),sheets:before.sheets.length+3,charts:before.charts+3,new_sheets:names,new_manual_cells:data.manual_cells,archive_data_sha256:digest(await fs.readFile(dataPath))});console.log('STAGED_AWAITING_CHECKS');
