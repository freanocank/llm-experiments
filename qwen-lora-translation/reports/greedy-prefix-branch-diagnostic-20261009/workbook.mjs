import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile, Workbook} from '@oai/artifact-tool';
import JSZip from 'jszip';

const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.greedy-prefix-staging.xlsx');
const report=path.join(root,'reports/greedy-prefix-branch-diagnostic-20261009');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const names=["同前缀案例复核","同前缀概率诊断"];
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
   const query={kind:'region,formula,computedStyle,thread,conditionalFormatting',sheetId:name,range:'A1:AG40',maxChars:8000,tableMaxRows:8,tableMaxCols:8,tableMaxCellChars:160,options:{maxResults:100}};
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
  const backup=path.join(parent,'.backups','greedy-prefix-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
  await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
const views=[
 [names[0],'A4:C5','source.png'],[names[0],'D4:F5','full-reference-and-output.png'],
 [names[0],'G4:M5','interpretation-and-manual.png'],[names[0],'G8:M11','semantic-limits.png'],
 [names[1],'A4:I8','probability-detail.png'],[names[1],'J4:T6','logical-scores.png'],
 [names[1],'A39:T44','notes-full.png'],[names[1],'V12:AG28','branch-margin.png'],
 [names[1],'V36:AG52','period-probability.png']
];
async function renderViews(book,list){for(const [sheetName,range,file]of list){const b=await book.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));}}
if(process.argv.includes('--verify-saved')){
 const r=await read(receipt);if(digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Stage drift');
 const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
 await renderViews(saved,views.filter(x=>x[2].includes('margin')||x[2].includes('period-')).map(x=>[x[0],x[1],'saved-'+x[2]]));
 await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:2});console.log('TWO_SAVED_CHARTS_RENDERED');process.exit(0);
}
const sourceSHA=digest(await fs.readFile(input));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
if(process.argv.includes('--inspect')){
 await write(path.join(dir,'workbook-before.json'),{source_sha256:sourceSHA,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)});
 await renderViews(wb,[['错误片段概率诊断','D4:K6','baseline-style.png']]);
 console.log('BASELINE_INSPECTED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --inspect/--stage/--verify-saved/--commit');
const before=await read(path.join(dir,'workbook-before.json')),data=await read(path.join(dir,'archive-data.json'));
if(sourceSHA!==before.source_sha256||wb.worksheets.items.some(s=>names.includes(s.name)))throw Error('Source drift or duplicate append');
for(const f of data.sources)if(digest(await fs.readFile(f.path))!==f.sha256)throw Error('Source drift '+f.path);
const font='Helvetica Neue';
const head={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:48};
const cases=wb.worksheets.add(names[0]),s=wb.worksheets.add(names[1]);
for(const sh of[cases,s]){sh.showGridLines=false;sh.freezePanes.freezeRows(4);sh.getRange(sh===cases?'A1:M13':'A1:AG53').format={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};}
function title(sh,last,text,sub){sh.getRange(`A1:${last}1`).merge();sh.getRange('A1').values=[[text]];sh.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};sh.getRange(`A2:${last}2`).merge();sh.getRange('A2').values=[[sub]];sh.getRange('A2').format.rowHeight=36;}
title(cases,'M','实际生成前缀：八条全文与解释','所有文字均来自冻结语料和历史输出。黄色两列留给人工评价；助手分析不是人工金标。');
cases.getRange('A4:M4').values=[['问题','条目ID','英文原文','未改写项目原译','局部61完整历史输出','共同实际前缀','实际分支','项目原译分支','局部61首次token分歧','逐项解释与限制','诊断性质','我的判断','我的评价']];
cases.getRange('A4:M4').format=head;cases.getRange('A5:M12').values=data.case_rows;
for(const[range,width]of[['A:A',18],['B:B',29],['C:C',75],['D:F',64],['G:H',46],['I:I',28],['J:J',68],['K:K',29],['L:L',20],['M:M',50]])cases.getRange(range).format.columnWidth=width;
cases.getRange('A5:M12').format.rowHeight=360;cases.tables.add('A4:M12',true,'GreedyPrefixFullCases');
cases.getRange('L5:M12').format.fill='#FFF2CC';cases.getRange('L5:L12').dataValidation={rule:{type:'list',values:['待复核','同意','不同意','需上下文']}};
title(s,'T','四个冻结模型：相同真实前缀的分支概率','原生缓存回放，56独立输入、64逻辑分数。分词路径的概率不等于语义正确率；本次没有训练更新。');
s.getRange('A4:T4').values=[['问题','模型','实际首分歧token','项目首分歧token','实际token logp','项目token logp','项目减实际 logp','实际token排名','项目token排名','实际分支token数','项目分支token数','实际分支logp和','项目分支logp和','实际分支平均logp','项目分支平均logp','诊断性质','条目ID','来源','我的判断','我的评价']];
s.getRange('A4:T4').format=head;s.getRange('A5:T36').values=data.detail_rows;
for(let i=0;i<data.detail_rows.length;i++){if(data.detail_rows[i][4]!==null)s.getRange(`G${i+5}`).formulas=[[`=F${i+5}-E${i+5}`]];}
for(const[range,width]of[['A:A',19],['B:B',14],['C:D',20],['E:O',17],['P:P',33],['Q:Q',29],['R:R',54],['S:S',20],['T:T',44],['V:Z',18],['AA:AG',9]])s.getRange(range).format.columnWidth=width;
s.getRange('A5:T36').format.rowHeight=56;s.getRange('E5:G36').setNumberFormat('0.00000');s.getRange('L5:O36').setNumberFormat('0.00000');s.getRange('H5:K36').setNumberFormat('0');
s.tables.add('A4:T36',true,'GreedyPrefixFourModelScores');s.getRange('S5:T36').format.fill='#FFF2CC';s.getRange('S5:S36').dataValidation={rule:{type:'list',values:['待复核','同意','不同意','需上下文']}};
for(let i=0;i<data.notes.length;i++){const row=39+i;s.getRange(`A${row}:T${row}`).merge();s.getRange(`A${row}`).values=[[data.notes[i]]];s.getRange(`A${row}:T${row}`).format.rowHeight=36;}
s.getRange('V4:Z4').values=[['指定分词路径','G750','普通61','重复61','局部61']];s.getRange('V4:Z4').format=head;
s.getRange('V5:V10').values=data.helper.map(r=>[r[0]]);s.getRange('W5:Z10').formulas=data.helper.map(r=>r.slice(1));s.getRange('W5:Z10').setNumberFormat('0.00000');
s.getRange('V29:AG29').merge();s.getRange('V29').values=[['同字两项无差值，不入图；狼熊两分支均正确。凡人首token为“的人类”对“的”，不可当作语义排名。']];s.getRange('V29:AG29').format.rowHeight=38;
s.getRange('V30:X30').values=[['动态句后续写','已经概率','句号概率']];s.getRange('V30:X30').format=head;s.getRange('V31:V34').values=data.period_helper.map(r=>[r[0]]);s.getRange('W31:X34').formulas=data.period_helper.map(r=>r.slice(1));s.getRange('W31:X34').setNumberFormat('0.00%');
for(const spec of[
 {ranges:['V4:V10','W4:W10','X4:X10','Y4:Y10','Z4:Z10'],title:'指定首token的logp差，非语义正确率',from:'V12',to:'AG28',min:-14,max:0,fmt:'0.0',colors:['#788492','#2D5278','#B4872A','#447866']},
 {ranges:['V30:V34','W30:W34','X30:X34'],title:'动态完整句后：已经与句号的概率',from:'V36',to:'AG52',min:0,max:0.25,fmt:'0%',colors:['#B4872A','#2D5278']}
]){
 const c=s.charts.add('bar',spec.ranges.map(r=>s.getRange(r)));c.title=spec.title;c.titleTextStyle.fontSize=13;c.titleTextStyle.typeface=font;c.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};c.yAxis={min:spec.min,max:spec.max,numberFormatCode:spec.fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};c.series.items.forEach((z,i)=>z.fill=spec.colors[i]);c.setPosition(spec.from,spec.to);
}
wb.recalculate();
await fs.writeFile(path.join(dir,'workbook-formula-scan.ndjson'),(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!',options:{useRegex:true,maxResults:20}})).ndjson);
await renderViews(wb,views);await exportBounded(wb,staged);
if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User edits during stage');await preserveViews();
const result={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,sheets:before.sheets.length+2,charts:before.charts+2,new_manual_cells:80,archive_data_sha256:digest(await fs.readFile(path.join(dir,'archive-data.json')))};
await write(receipt,result);console.log(JSON.stringify(result));
