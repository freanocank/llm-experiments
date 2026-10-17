import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';

const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.independent-test300-staging.xlsx');
const report=path.join(root,'reports/independent-test300-20260927');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const names=['独立测试结果','独立测试逐条','独立测试盲评','独立测试重复'];
const receipt=path.join(dir,'workbook-update-receipt.json');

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
  await fs.writeFile(staged,await next.generateAsync({type:'nodebuffer',compression:'DEFLATE',compressionOptions:{level:6}}));
}
if(process.argv.includes('--commit')){
  const r=await read(receipt),v=await read(path.join(dir,'workbook-preservation-check.json')),i=await read(path.join(dir,'workbook-visual-check.json'));
  if(r.status!=='STAGED'||v.status!=='PASS'||i.status!=='PASS'||v.staged_sha256!==r.staged_sha256||i.staged_sha256!==r.staged_sha256||v.source_sha256!==r.prior_sha256||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Files changed or checks incomplete');
  const backup=path.join(parent,'.backups','independent-test300-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
  await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
const sourceSHA=digest(await fs.readFile(input));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
async function render(sheet,range,file){const b=await wb.render({sheetName:sheet,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--inspect')){
  await render('GRPO种子对照','A1:G12','before-summary.png');
  await render('GRPO种子逐条','I4:P6','before-review.png');
  await write(path.join(dir,'workbook-before.json'),{source_sha256:sourceSHA,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)});
  console.log('INSPECTED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --inspect, --stage or --commit');
const before=await read(path.join(dir,'workbook-before.json'));
if(before.source_sha256!==sourceSHA||names.some(n=>wb.worksheets.items.some(s=>s.name===n)))throw Error('Source changed or test sheets already exist');
const audit=await read(path.join(report,'independent-audit.json'));
if(audit.status!=='PASS')throw Error('Independent test audit not passed');
const summary=await read(path.join(report,'summary.json')),rows=await read(path.join(report,'comparison.local.json'));
for(const f of audit.files)if(digest(await fs.readFile(f.path))!==f.sha256)throw Error('Audited source changed: '+f.path);
if(rows.length!==300||new Set(rows.map(r=>r.segment_id)).size!==300)throw Error('Test population');
const assignments=(await read(path.join(root,'runs/2026-09-27_independent_test300_01/inputs/blind-review-assignment.json'))).assignments;
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:40};
const sheets=names.map(n=>wb.worksheets.add(n));for(const sh of sheets)sh.showGridLines=false;
function title(sh,t,sub){sh.getRange('A1').values=[[t]];sh.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};sh.getRange('A2').values=[[sub]];sh.getRange('A2').format={font:{name:font,size:11},rowHeight:28};}
function literal(t){return typeof t==='string'&&t.startsWith('=')?"'"+t:t;}
function rowHeights(sh,data,last){data.forEach((values,i)=>{const lines=Math.max(...values.filter(v=>typeof v==='string').map(t=>t.split('\n').reduce((n,s)=>n+Math.max(1,Math.ceil([...s].reduce((w,c)=>w+(c.codePointAt(0)>255?14:7),0)/320)),0)));sh.getRange('A'+(i+5)+':'+last+(i+5)).format.rowHeight=Math.min(405,Math.max(132,lines*16+24));});}
const metrics=['COMET','BLEU','chrF'],locals=['SFT_S','G_seed42','G_seed43','G_seed44'];
const ss=sheets[0];ss.getRange('A1:G40').format={font:{name:font,size:11,color:'#293647'},rowHeight:29};ss.getRange('A:A').format.columnWidth=29;ss.getRange('B:D').format.columnWidth=16;ss.getRange('E:F').format.columnWidth=17;ss.getRange('G:G').format.columnWidth=36;
title(ss,'独立300条翻译测试','2026-09-27；23个文本组，候选事先固定；DeepSeek重复10次。');
ss.getRange('A4:G4').values=[['系统','COMET','BLEU','chrF','固定选点','生成条数','说明']];ss.getRange('A4:G4').format=header;
ss.getRange('A5:G8').values=locals.map((c,i)=>[[ '原SFT','GRPO种子42','GRPO种子43','GRPO种子44'][i],...metrics.map(m=>summary.metrics[m][c]),[6928,750,750,500][i],300,i?'GRPO组数；全部种子保留':'SFT步骤；共同起点']);
ss.getRange('A9:A11').values=[['三GRPO均值'],['DeepSeek十轮均值'],['三GRPO均值减DeepSeek']];
ss.getRange('B9:D9').formulas=[['B','C','D'].map(c=>`=IF(COUNT(${c}6:${c}8)=3,AVERAGE(${c}6:${c}8),"")`)];
ss.getRange('B10:D10').formulas=[['B','C','D'].map(c=>`=IF(COUNT('独立测试重复'!${c}5:${c}14)=10,AVERAGE('独立测试重复'!${c}5:${c}14),"")`)];
ss.getRange('B11:D11').formulas=[['B','C','D'].map(c=>`=IF(COUNT(${c}9:${c}10)=2,${c}9-${c}10,"")`)];ss.getRange('F9:F10').values=[[900],[3000]];ss.getRange('G9:G10').values=[['仍只有300条独立源文'],['每轮300条，全部十轮计入']];
ss.getRange('A5:G11').format={...body,rowHeight:38};ss.getRange('B5:B11').setNumberFormat('0.00000');ss.getRange('C5:D11').setNumberFormat('0.000');
ss.getRange('A14:D14').values=[['三GRPO均值减DeepSeek','差值','95%区间下限','95%区间上限']];ss.getRange('A14:D14').format=header;
ss.getRange('A15:D17').values=metrics.map(m=>[m,summary.comparisons[m].delta,...(summary.comparisons[m].paired_group_plus_repeat_ci95??[null,null])]);ss.getRange('B15:D17').setNumberFormat('0.00000');
for(const[r,t]of [[19,'配对23个文本组并重采样API轮次，共2000次；不是逐句独立重采样。'],[20,'COMET主比较无法完整计算，不能证明三种子路线稳定领先。'],[21,`COMET空白系统：${summary.withheld_systems.join('、')}。存在超容量输出，整组均值不报，未丢掉坏样本计算。`],[22,'格式待审候选不等于已确认错误；人工盲评尚未完成。'],[23,'该测试不用于调整模型或重选节点；challenge100未使用。'],[25,'来源：independent-test300-20260927全量原始输出、可完整评分系统及独立复算。'],[26,'BLEU/chrF包含全部输出；COMET不是准确率。三个GRPO共用同一SFT起点。']])ss.getRange('A'+r).values=[[t]];
ss.getRange('A28:F28').values=[['系统','格式待审条数','长度截止','空输出','COMET P10','低于0.7条数']];ss.getRange('A28:F28').format=header;
ss.getRange('A29:F32').values=locals.map(c=>[c,summary.diagnostics[c].format_review_candidates,summary.diagnostics[c].caps,summary.diagnostics[c].empty,summary.diagnostics[c].COMET_P10,summary.diagnostics[c].COMET_below_0_7]);ss.getRange('E29:E32').setNumberFormat('0.00000');
const pair=sheets[1];title(pair,'独立测试逐条对照','J列填写偏好，K列自由评价；DeepSeek第1轮在I列，其余9轮在右侧。');
const headers=['序号','本地化键','英文原文','项目参考','原SFT','GRPO种子42','GRPO种子43','GRPO种子44','DeepSeek第1轮','偏好系统','我的评价','SFT COMET','G42 COMET','G43 COMET','G44 COMET','DS十轮逐条COMET均值','三GRPO均值减DS','格式待审系统','条目ID','分组ID',...Array.from({length:9},(_,i)=>`DeepSeek第${i+2}轮`)];
pair.getRange('A4:AC4').values=[headers];pair.getRange('A4:AC4').format=header;
const ds=Array.from({length:10},(_,i)=>`DS_${String(i+1).padStart(2,'0')}`);
const matrix=rows.map((r,i)=>[i+1,r.key,r.source,r.reference,...locals.map(c=>r.translations[c]),r.translations.DS_01,null,null,...locals.map(c=>r.COMET[c]),ds.every(c=>r.COMET[c]!=null)?ds.reduce((n,c)=>n+r.COMET[c],0)/10:null,null,Object.entries(r.format_review_flags).filter(([,v])=>v.length).map(([c])=>c).join(', '),r.segment_id,r.group_id,...ds.slice(1).map(c=>r.translations[c])]);
pair.getRange('A5:AC304').values=matrix.map(r=>r.map(literal));pair.getRange('Q5:Q304').formulas=rows.map((r,i)=>[`=IF(COUNT(M${i+5}:P${i+5})=4,AVERAGE(M${i+5}:O${i+5})-P${i+5},"")`]);pair.getRange('A5:AC304').format={...body,rowHeight:150};
pair.getRange('A:A').format.columnWidth=7;pair.getRange('B:B').format.columnWidth=29;pair.getRange('C:I').format.columnWidth=44;pair.getRange('J:J').format.columnWidth=18;pair.getRange('K:K').format.columnWidth=44;pair.getRange('L:Q').format.columnWidth=20;pair.getRange('R:T').format.columnWidth=29;pair.getRange('U:AC').format.columnWidth=44;pair.getRange('L5:Q304').setNumberFormat('0.00000');
pair.getRange('J5:K304').format.fill='#FFF2CC';pair.getRange('J5:J304').dataValidation={rule:{type:'list',values:['原SFT','GRPO42','GRPO43','GRPO44','DeepSeek','并列','均需修改']}};pair.tables.add('A4:AC304',true,'IndependentTestReview');pair.freezePanes.freezeRows(4);rowHeights(pair,matrix,'AC');
const blind=sheets[2];title(blind,'独立测试盲评','源文分层预选60条；每条A至E匿名顺序不同；I、J列记录判断。');blind.getRange('A4:L4').values=[['盲评序号','英文原文','项目参考','译文A','译文B','译文C','译文D','译文E','偏好译文','我的评价','条目ID','本地化键']];blind.getRange('A4:L4').format=header;
const byId=new Map(rows.map(r=>[r.segment_id,r]));const bm=assignments.map((a,i)=>{const r=byId.get(a.segment_id);return[i+1,r.source,r.reference,...'ABCDE'.split('').map(c=>r.translations[a.candidate_to_cell[c]]),null,null,r.segment_id,r.key];});
blind.getRange('A5:L64').values=bm.map(r=>r.map(literal));blind.getRange('A5:L64').format={...body,rowHeight:150};blind.getRange('A:A').format.columnWidth=9;blind.getRange('B:H').format.columnWidth=44;blind.getRange('I:I').format.columnWidth=16;blind.getRange('J:J').format.columnWidth=44;blind.getRange('K:L').format.columnWidth=29;blind.getRange('I5:J64').format.fill='#FFF2CC';blind.getRange('I5:I64').dataValidation={rule:{type:'list',values:['A','B','C','D','E','并列','均需修改']}};blind.tables.add('A4:L64',true,'IndependentBlindReview');blind.freezePanes.freezeRows(4);rowHeights(blind,bm,'L');
const rep=sheets[3];title(rep,'DeepSeek独立测试重复','同300条、同提示、10次推理；折线只表示调用轮次，不表示训练进步。');rep.getRange('A1:G30').format={font:{name:font,size:11,color:'#293647'},rowHeight:28};rep.getRange('A:G').format.columnWidth=21;
rep.getRange('A4:G4').values=[['调用轮次','COMET','BLEU','chrF','三GRPO均值COMET','三GRPO均值BLEU','三GRPO均值chrF']];rep.getRange('A4:G4').format=header;
rep.getRange('A5:D14').values=ds.map((c,i)=>[i+1,...metrics.map(m=>summary.metrics[m][c])]);rep.getRange('E5:G14').formulas=ds.map(()=>['B','C','D'].map(c=>`=IF(COUNT('独立测试结果'!$${c}$9)=1,'独立测试结果'!$${c}$9,"")`));
rep.getRange('A16:A19').values=[['十轮均值'],['样本标准差'],['最低'],['最高']];rep.getRange('B16:D19').formulas=['AVERAGE','STDEV','MIN','MAX'].map(fn=>['B','C','D'].map(c=>`=${fn}(${c}5:${c}14)`));rep.getRange('B5:G19').setNumberFormat('0.00000');
rep.getRange('A22').values=[['每轮300条，不是3000个独立源文。训练随机性与API推理波动分别报告。']];rep.getRange('A24').values=[['API成功请求数']];rep.getRange('B24').values=[[summary.api_run.successful_requests]];rep.getRange('A25').values=[['累计预算预留上界USD']];rep.getRange('B25').values=[[summary.api_run.conservative_reserved_usd]];rep.getRange('A26').values=[['成功调用高峰价估计USD']];rep.getRange('B26').values=[[summary.api_run.peak_usage_estimate_usd]];rep.getRange('A27').values=[['费用估计不是实际账单；预留包括可能失败的尝试。']];rep.getRange('B25:B26').setNumberFormat('0.0000');
for(const[col,base,label,start,end,fmt]of [['B','E','COMET：10次推理','I4','S21','0.000'],['C','F','BLEU：10次推理','I24','S41','0.00'],['D','G','chrF：10次推理','I44','S61','0.00']]){
  const ranges=[rep.getRange('A4:A14'),rep.getRange(`${col}4:${col}14`)];
  if(summary.comparisons[metrics[['B','C','D'].indexOf(col)]].GRPO_mean!=null)ranges.push(rep.getRange(`${base}4:${base}14`));
  const chart=rep.charts.add('line',ranges);chart.title=label;chart.titleTextStyle.typeface=font;chart.titleTextStyle.fontSize=13;chart.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};chart.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};chart.yAxis={numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};chart.series.items[0].fill='#2D5278';if(chart.series.items.length>1)chart.series.items[1].fill='#B4872A';chart.setPosition(start,end);
}
const inspection=await wb.inspect({kind:'table',range:names[0]+'!A4:G17',include:'values,formulas',tableMaxRows:14,tableMaxCols:7,maxChars:3500});await fs.writeFile(path.join(dir,'workbook-inspection.ndjson'),inspection.ndjson);
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}});await fs.writeFile(path.join(dir,'workbook-formula-scan.ndjson'),scan.ndjson);
for(const[sh,range,file]of [[names[0],'A1:G23','test-summary.png'],[names[0],'A25:G32','test-diagnostics.png'],[names[1],'A1:I6','test-pairs.png'],[names[1],'J4:Q6','test-notes.png'],[names[2],'A1:H6','test-blind.png'],[names[2],'I4:L6','test-blind-notes.png'],[names[3],'A1:G19','test-repeat-table.png'],[names[3],'I4:S21','test-repeat-comet.png'],[names[3],'I24:S41','test-repeat-bleu.png'],[names[3],'I44:S61','test-repeat-chrf.png']])await render(sh,range,file);
await(await SpreadsheetFile.exportXlsx(wb)).save(staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User edited original workbook during staging');await preserveViews();
const r={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,sheets:before.sheets.length+4,charts:before.charts+3,appended_translations:4200,new_manual_cells:720,old_sheets_untouched:true};await write(receipt,r);console.log(JSON.stringify(r));
