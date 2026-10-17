import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile, Workbook} from '@oai/artifact-tool';
import JSZip from 'jszip';

const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.ul-context-refresh-staging.xlsx');
const report=path.join(root,'reports/ul-context-refresh-20261009');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const names=["上下文刷新结果", "上下文刷新训练", "上下文刷新开发逐条", "上下文刷新回归逐条", "上下文刷新诊断", "上下文刷新案例", "上下文刷新训练数据", "UL上下文对照"];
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
  // The eight new tabs are the only intended worksheet edits. Restore the old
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
if(process.argv.includes('--repair-legacy-components')){
 const r=await read(receipt);
 if(r.status!=='STAGED'||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Files changed before preservation repair');
 await preserveViews();r.staged_sha256=digest(await fs.readFile(staged));r.legacy_repaired_utc=new Date().toISOString();await write(receipt,r);console.log('LEGACY_COMPONENTS_RESTORED_NEW_STAGE_REQUIRES_ALL_CHECKS');process.exit(0);
}
if(process.argv.includes('--repair-memory-axis')){
 const r=await read(receipt);
 if(r.status!=='STAGED'||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Files changed before axis repair');
 const attempt=path.join(dir,'axis-repair-before-'+new Date().toISOString().replaceAll(':','-'));
 await fs.mkdir(attempt);
 await fs.copyFile(staged,path.join(attempt,'staged.xlsx'),1);
 for(const p of ['workbook-update-receipt.json','workbook-preservation-check.json','workbook-saved-render-check.json','memory.png','saved-memory.png'])await fs.copyFile(path.join(dir,p),path.join(attempt,p),1);
 const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
 const matches=saved.worksheets.getItem(names[1]).charts.items.filter(c=>String(c.title.text)==='累计Metal峰值 GiB');
 if(matches.length!==1)throw Error('Memory chart identity ambiguous');
 // Axis config min/max is documented by Workbook.help('chart.axis.set').
 matches[0].yAxis={min:0,max:48,majorUnit:12};
 await exportBounded(saved,staged);await preserveViews();
 r.staged_sha256=digest(await fs.readFile(staged));r.axis_repair={utc:new Date().toISOString(),prior_attempt:attempt,min_GiB:0,max_GiB:48,source_values_changed:false};
 await write(receipt,r);console.log('MEMORY_AXIS_REPAIRED_ALL_CHECKS_REQUIRED');process.exit(0);
}
if(process.argv.includes('--commit')){
  const r=await read(receipt),v=await read(path.join(dir,'workbook-preservation-check.json')),i=await read(path.join(dir,'workbook-visual-check.json'));
  if(r.status!=='STAGED'||v.status!=='PASS'||i.status!=='PASS'||v.staged_sha256!==r.staged_sha256||i.staged_sha256!==r.staged_sha256||v.source_sha256!==r.prior_sha256||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Files changed or checks incomplete');
  const backup=path.join(parent,'.backups','ul-context-refresh-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
  await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
if(process.argv.includes('--annotate-unavailable')){
 const r=await read(receipt);
 if(r.status!=='STAGED'||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Files changed before missing-data annotation');
 const data=await read(path.join(dir,'archive-data.json'));
 if(data.sheets[0].values.some(v=>v.range==='A26'))throw Error('Annotation already exists');
 const note='空白不等于0：G750历史回归COMET因全文超容量未得整组分数；历史长度截止缺记录也保留空白。';
 const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
 const sh=saved.worksheets.getItem(names[0]);sh.getRange('A26').values=[[note]];
 sh.getRange('A26:H26').merge();sh.getRange('A26:H26').format={font:{name:'Helvetica Neue',size:11,color:'#293647'},wrapText:true,verticalAlignment:'top',rowHeight:42};
 const b=await saved.render({sheetName:names[0],range:'A18:H26',scale:1,format:'png'});await fs.writeFile(path.join(dir,'unavailable-note.png'),new Uint8Array(await b.arrayBuffer()));
 await exportBounded(saved,staged);await preserveViews();
 data.sheets[0].values.push({range:'A26',values:[[note]]});await write(path.join(dir,'archive-data.json'),data);
 r.staged_sha256=digest(await fs.readFile(staged));r.archive_data_sha256=digest(await fs.readFile(path.join(dir,'archive-data.json')));r.presentation_note_repair_utc=new Date().toISOString();await write(receipt,r);
 console.log('UNAVAILABLE_NOTE_ADDED_NEW_STAGE_REQUIRES_ALL_CHECKS');process.exit(0);
}
if(process.argv.includes('--verify-saved')){
  const r=await read(receipt),b=await fs.readFile(staged);if(digest(b)!==r.staged_sha256)throw Error('Staged hash changed');
  const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
  for(const[range,name]of [['X11:AH27','sft-loss'],['X30:AH46','valid-loss'],['X49:AH65','gradient'],['X68:AH84','time'],['X87:AH103','tokens'],['X106:AH122','memory'],['X125:AH141','focus']]){
    const blob=await saved.render({sheetName:names[1],range,scale:1,format:'png'});await fs.writeFile(path.join(dir,`saved-${name}.png`),new Uint8Array(await blob.arrayBuffer()));
  }
  await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:7,utc:new Date().toISOString()});
  console.log('SAVED_WORKBOOK_REIMPORTED_AND_CHARTS_RENDERED');process.exit(0);
}
const sourceSHA=digest(await fs.readFile(input));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
async function render(sheet,range,file){const b=await wb.render({sheetName:sheet,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--inspect')){
 await render('错误前缀核查','A1:K10','before-summary.png');await render('错误前缀案例','J4:K6','before-review.png');
 await write(path.join(dir,'workbook-before.json'),{source_sha256:sourceSHA,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)});console.log('INSPECTED_CURRENT_SOURCE');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --inspect, --stage, --verify-saved or --commit');
const before=await read(path.join(dir,'workbook-before.json'));
if(before.source_sha256!==sourceSHA||names.some(n=>wb.worksheets.items.some(s=>s.name===n)))throw Error('Source changed or appended sheets already exist');
const audit=await read(path.join(report,'independent-audit.json'));
if(audit.status!=='PASS'||digest(await fs.readFile(audit.summary.path))!==audit.summary.sha256)throw Error('Scientific audit changed');
const data=await read(path.join(dir,'archive-data.json'));
if(JSON.stringify(data.sheets.map(s=>s.name))!==JSON.stringify(names)||data.new_manual_cells!==1184+2*data.counts.cases)throw Error('Archive data schema differs');
for(const p of data.sources)if(digest(await fs.readFile(p.path))!==p.sha256)throw Error('Archive source drift: '+p.path);
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:40};
function literal(t){return typeof t==='string'&&t.startsWith('=')?"'"+t:t;}
function height(s,row,texts,last){const lines=Math.max(...texts.map(t=>String(t??'').split('\n').reduce((n,x)=>n+Math.max(1,Math.ceil([...x].reduce((a,c)=>a+(c.codePointAt(0)>255?14:7),0)/320)),0)));s.getRange(`A${row}:${last}${row}`).format.rowHeight=Math.min(405,Math.max(140,lines*16+24));}
const sheets=names.map(n=>wb.worksheets.add(n));
for(let i=0;i<sheets.length;i++){
 const sh=sheets[i],spec=data.sheets[i];sh.showGridLines=false;
 for(const p of spec.values)sh.getRange(p.range).values=p.values.map(r=>r.map(literal));
 for(const p of spec.formulas)sh.getRange(p.range).formulas=p.formulas;
 sh.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};sh.getRange('A2').format={font:{name:font,size:11},rowHeight:40};
 if(i>=2){
  const last=['R','R','S','P','Q','R'][i-2],count=[200,300,27,data.counts.cases,61,4][i-2];
  sh.getRange(`A1:${last}1`).merge();sh.getRange(`A2:${last}2`).merge();sh.getRange(`A4:${last}4`).format=header;
  sh.getRange(`A5:${last}${count+4}`).format={...body,rowHeight:140};sh.getRange('A:A').format.columnWidth=7;
  sh.getRange('B:G').format.columnWidth=44;
  const matrix=spec.values.find(p=>p.range===`A5:${last}${count+4}`).values;
  matrix.forEach((r,j)=>height(sh,j+5,r.slice(1,7).concat(i===4?[r[9]]:i===5?[r[8]]:i>=6?[r[4]]:[]),last));
  if(i===2||i===3){sh.getRange('H:H').format.columnWidth=44;sh.getRange('I:K').format.columnWidth=18;sh.getRange('L:L').format.columnWidth=23;sh.getRange('M:M').format.columnWidth=44;sh.getRange('N:N').format.columnWidth=19;sh.getRange('O:R').format.columnWidth=29;sh.getRange(`I5:K${count+4}`).setNumberFormat('0.00000');sh.getRange(`N5:N${count+4}`).setNumberFormat('0.00000');}
  if(i===4){sh.getRange('G:G').format.columnWidth=44;sh.getRange('H:I').format.columnWidth=28;sh.getRange('J:J').format.columnWidth=50;sh.getRange('K:M').format.columnWidth=29;sh.getRange('N:O').format.columnWidth=16;sh.getRange('P:P').format.columnWidth=44;sh.getRange('Q:Q').format.columnWidth=24;sh.getRange('R:S').format.columnWidth=44;}
  if(i===6){sh.getRange('N:O').format.columnWidth=44;sh.getRange('P:Q').format.columnWidth=18;sh.getRange('E:G').format.columnWidth=45;sh.getRange('H:K').format.columnWidth=25;sh.getRange('L:L').format.columnWidth=24;sh.getRange('M:M').format.columnWidth=44;}
  if(i===7){sh.getRange('B:E').format.columnWidth=50;sh.getRange('F:M').format.columnWidth=24;sh.getRange('N:O').format.columnWidth=32;sh.getRange('P:P').format.columnWidth=26;sh.getRange('Q:R').format.columnWidth=44;}
  if(i===5){sh.getRange('P:P').format.columnWidth=44;sh.getRange('H:H').format.columnWidth=30;sh.getRange('I:I').format.columnWidth=50;sh.getRange('J:J').format.columnWidth=23;sh.getRange('K:K').format.columnWidth=44;sh.getRange('L:N').format.columnWidth=32;sh.getRange('O:O').format.columnWidth=20;sh.getRange(`O5:O${data.counts.cases+4}`).setNumberFormat('0.00000');}
 }
 for(const t of spec.tables)sh.tables.add(t.range,true,t.name);
 for(const m of spec.manual){sh.getRange(m.range).format.fill='#FFF2CC';sh.getRange(m.validation).dataValidation={rule:{type:'list',values:m.labels}};}
 sh.freezePanes.freezeRows(4);
}
const ss=sheets[0];ss.getRange('A1:H100').format={...body,rowHeight:30};ss.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};ss.getRange('A:A').format.columnWidth=28;ss.getRange('B:D').format.columnWidth=17;ss.getRange('E:H').format.columnWidth=19;ss.getRange('A1:H1').merge();ss.getRange('A2:H2').merge();
for(const start of [4,18]){ss.getRange(`A${start}:H${start}`).format=header;ss.getRange(`B${start+1}:B${start+7}`).setNumberFormat('0.00000');ss.getRange(`C${start+1}:D${start+7}`).setNumberFormat('0.000');}
for(const r of [26,30,31,32,...Array.from({length:12},(_,i)=>i+62)]){ss.getRange(`A${r}:H${r}`).merge();ss.getRange(`A${r}:H${r}`).format.rowHeight=42;}
ss.getRange('A34:F34').format=header;ss.getRange('D35:F58').setNumberFormat('0.00000');ss.getRange('A35:F58').format.rowHeight=40;
const tr=sheets[1];tr.getRange('A1:W1').merge();tr.getRange('A2:W2').merge();tr.getRange('A:W').format.columnWidth=17;tr.getRange('A4:W4').format=header;tr.getRange('AI4:AP4').format=header;tr.getRange('AI:AP').format.columnWidth=18;tr.getRange('AK5:AN48').setNumberFormat('0.0000');tr.getRange('AL5:AL48').setNumberFormat('0');tr.getRange('AP5:AP20').setNumberFormat('0.0000');tr.getRange('A5:W48').format={...body,rowHeight:24};tr.getRange('C5:J48').setNumberFormat('0.0000');tr.getRange('M5:P48').setNumberFormat('0.0000');tr.getRange('Q5:R48').setNumberFormat('#,##0');tr.getRange('T5:U7').setNumberFormat('0.00000');tr.getRange('AI5:AJ48').setNumberFormat('0.000');
for(const[cols,label,start,end,fmt]of [[['A4:A48','M4:M48','N4:N48'],'DPO分量：9步均值','X11','AH27','0.000'],[['S4:S7','T4:T7','U4:U7'],'全200条原生验证loss','X30','AH46','0.000'],[['A4:A48','E4:E48','F4:F48'],'裁剪前梯度范数','X49','AH65','0.0'],[['A4:A48','O4:O48','P4:P48'],'更新及辅助诊断累计秒','X68','AH84','0.0'],[['A4:A48','Q4:Q48','R4:R48'],'原译监督token累计','X87','AH103','#,##0'],[['A4:A48','AI4:AI48','AJ4:AJ48'],'累计Metal峰值 GiB','X106','AH122','0.0'],[['AO4:AO'+(4+data.counts.focus_update_groups),'AP4:AP'+(4+data.counts.focus_update_groups)],'错词UL批均值（各步条目不同）','X125','AH141','0.00']]){
 const c=tr.charts.add(label==='累计Metal峰值 GiB'?'bar':'line',cols.map(x=>tr.getRange(x)));c.title=label;c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};c.yAxis={numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};if(label==='累计Metal峰值 GiB')c.yAxis={min:0,max:48,majorUnit:12};c.series.items.forEach((s,i)=>{const color=c.series.items.length===1||i===1?'#B4872A':'#2D5278';s.fill=color;if(c.type==='line')s.line={fill:color,style:'solid',width:2};});c.setPosition(start,end);
}
wb.recalculate();
await fs.writeFile(path.join(dir,'workbook-inspection.ndjson'),(await wb.inspect({kind:'table',range:names[0]+'!A4:H11',include:'values,formulas',tableMaxRows:8,tableMaxCols:8,maxChars:6500})).ndjson);
await fs.writeFile(path.join(dir,'workbook-formula-scan.ndjson'),(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}})).ndjson);
for(const[sh,range,file]of [[names[0],'A1:H11','dev-results.png'],[names[0],'A18:H25','reg-results.png'],[names[0],'A30:H32','decision.png'],[names[0],'A35:F40','intervals.png'],[names[0],'A62:H73','caveats.png'],[names[1],'A1:K8','training-table.png'],[names[1],'X11:AH27','sft-loss.png'],[names[1],'X30:AH46','valid-loss.png'],[names[1],'X49:AH65','gradient.png'],[names[1],'X68:AH84','time.png'],[names[1],'X87:AH103','tokens.png'],[names[1],'X106:AH122','memory.png'],[names[1],'X125:AH141','focus.png'],[names[1],'AK4:AN8','focus-table.png'],[names[2],'B4:H6','dev.png'],[names[3],'F4:H6','regression.png'],[names[3],'L4:R6','notes.png'],[names[4],'E5:G6','diagnostic-outputs.png'],[names[4],'H5:J6','diagnostic-reasons.png'],[names[4],'P4:R6','diagnostic-human.png'],[names[5],'H21:K23','case-repeat-notes.png'],[names[6],'B4:E6','actual-data.png'],[names[6],'H4:M6','actual-data-notes.png'],[names[6],'N48:Q49','actual-focus-span.png'],[names[7],'B4:E6','contexts-fulltext.png'],[names[7],'F4:M8','contexts-masks.png'],[names[7],'P4:R8','contexts-manual.png']])await render(sh,range,file);
await exportBounded(wb,staged);
if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User edited workbook during staging');await preserveViews();
const receiptData={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,sheets:before.sheets.length+8,charts:before.charts+7,appended_new_model_translations:500,new_training_side_diagnostic_translations:27,paired_training_side_diagnostic_cache_reused:108,new_manual_cells:data.new_manual_cells,old_sheets_untouched:true,archive_data_sha256:digest(await fs.readFile(path.join(dir,'archive-data.json')))};
await write(receipt,receiptData);console.log(JSON.stringify(receiptData));
