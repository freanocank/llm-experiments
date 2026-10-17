import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';

const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.replay-pilot-staging.xlsx');
const report=path.join(root,'reports/replay-pilot-20260927');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const names=['变量回放结果','变量回放训练','变量回放开发逐条','变量回放回归逐条'];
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
  const backup=path.join(parent,'.backups','replay-pilot-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
  await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
if(process.argv.includes('--verify-saved')){
  const r=await read(receipt),b=await fs.readFile(staged);if(digest(b)!==r.staged_sha256)throw Error('Staged hash changed');
  const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
  for(const[range,name]of [['P11:Z27','loss'],['P30:Z46','valid-loss'],['P49:Z65','gradient'],['P68:Z84','memory']]){
    const blob=await saved.render({sheetName:names[1],range,scale:1,format:'png'});await fs.writeFile(path.join(dir,`saved-${name}.png`),new Uint8Array(await blob.arrayBuffer()));
  }
  await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:4,utc:new Date().toISOString()});
  console.log('SAVED_WORKBOOK_REIMPORTED_AND_CHARTS_RENDERED');process.exit(0);
}
const sourceSHA=digest(await fs.readFile(input));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
async function render(sheet,range,file){const b=await wb.render({sheetName:sheet,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--inspect')){
  await render('独立测试结果','A1:G17','before-summary.png');
  await render('独立测试逐条','I4:P6','before-review.png');
  await write(path.join(dir,'workbook-before.json'),{source_sha256:sourceSHA,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)});
  console.log('INSPECTED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --inspect, --stage or --commit');
const before=await read(path.join(dir,'workbook-before.json'));
if(before.source_sha256!==sourceSHA||names.some(n=>wb.worksheets.items.some(s=>s.name===n)))throw Error('Source changed or sheets already exist');
const audit=await read(path.join(report,'independent-audit.json'));
if(audit.status!=='PASS'||digest(await fs.readFile(audit.summary_file.path))!==audit.summary_file.sha256)throw Error('Scientific audit changed');
const summary=await read(path.join(report,'summary.json')),config=await read(path.join(root,'configs/replay_pilot_20260927.json'));
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:40};
const sheets=names.map(n=>wb.worksheets.add(n));for(const s of sheets)s.showGridLines=false;
function title(s,t,sub){s.getRange('A1').values=[[t]];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};s.getRange('A2').values=[[sub]];s.getRange('A2').format={font:{name:font,size:11},rowHeight:28};}
function literal(t){return typeof t==='string'&&t.startsWith('=')?"'"+t:t;}
const ss=sheets[0];ss.getRange('A1:H45').format={...body,rowHeight:29};ss.getRange('A:A').format.columnWidth=28;ss.getRange('B:D').format.columnWidth=16;ss.getRange('E:H').format.columnWidth=20;
title(ss,'复杂变量回放对照','同一GRPO起点；每组256次更新、13616监督token；固定最终步，无新API。');
ss.getRange('A1:H1').merge();ss.getRange('A2:H2').merge();
const systems=['SFT_S','G_parent','random_matched','targeted'],labels=['原SFT','未回放GRPO','随机匹配回放','复杂变量回放'];
for(const[split,start]of [['dev200',4],['regression300',15]]){
  const d=summary.splits[split];ss.getRange(`A${start}:H${start}`).values=[[split==='dev200'?'开发集200条':'已揭示回归300条','COMET','BLEU','chrF','长度截止','空输出','结构待审条数','说明']];ss.getRange(`A${start}:H${start}`).format=header;
  ss.getRange(`A${start+1}:H${start+4}`).values=systems.map((k,i)=>[labels[i],...['COMET','BLEU','chrF'].map(m=>d.metrics[m][k]),d.diagnostics[k].caps,d.diagnostics[k].empty,d.diagnostics[k].syntax_review_candidates,'固定模型或固定256步']);
  ss.getRange(`A${start+5}:H${start+5}`).values=[['DeepSeek十轮均值',...['COMET','BLEU','chrF'].map(m=>d.comparisons[m].DeepSeek10_mean),null,null,null,'使用既有缓存']];
  ss.getRange(`A${start+6}`).values=[['复杂减随机']];ss.getRange(`B${start+6}:D${start+6}`).formulas=[['B','C','D'].map(c=>`=IF(COUNT(${c}${start+3}:${c}${start+4})=2,${c}${start+4}-${c}${start+3},"")`)];
  ss.getRange(`A${start+1}:H${start+6}`).format={...body,rowHeight:35};ss.getRange(`B${start+1}:B${start+6}`).setNumberFormat('0.00000');ss.getRange(`C${start+1}:D${start+6}`).setNumberFormat('0.000');
}
ss.getRange('A25:E25').values=[['复杂减随机：描述性区间','指标','差值','95%下限','95%上限']];ss.getRange('A25:E25').format=header;
ss.getRange('A26:E31').values=['dev200','regression300'].flatMap(s=>['COMET','BLEU','chrF'].map(m=>{const v=summary.splits[s].comparisons[m].pairs.targeted_minus_random_matched;return[s==='dev200'?'开发集':'已揭示回归',m,v.delta,...(v.ci95??[null,null])];}));ss.getRange('C26:E31').setNumberFormat('0.00000');
for(const[r,t]of [[34,'结构规则是待审线索，不能将代词合并直接算错。人工评价尚未完成。'],[35,'COMET空白表示整组无法完整评分，没有删除超容量条目计算均值。'],[36,'单起点、单次回放；回归300条已被看过，不能据此宣称新的独立胜出。'],[37,'两组45条交集；随机组含93条复杂文本，目标组256条。其余控制条件相同。'],[38,'各组输入前缀token与耗时不相同；监督token和更新次数逐步匹配。'],[40,'来源：replay-pilot-20260927完整原始译文、评分、训练日志及独立复算。']])ss.getRange('A'+r).values=[[t]];
for(const r of [34,35,36,37,38,40])ss.getRange(`A${r}:H${r}`).merge();
const tr=sheets[1];title(tr,'回放训练记录','全部512次更新；平滑线为最近32步按监督token加权均值，原始loss同时保留。');
tr.getRange('A4:N4').values=[['更新步','监督token','随机loss','复杂loss','随机梯度范数','复杂梯度范数','随机耗时秒','复杂耗时秒','随机峰值GB','复杂峰值GB','随机32步损失','复杂32步损失','随机加权损失','复杂加权损失']];tr.getRange('A4:N4').format=header;
const logs={},valid={};for(const a of ['random_matched','targeted']){const run=path.join(root,config.arms[a].run);logs[a]=(await fs.readFile(path.join(run,'logs/train_steps.jsonl'),'utf8')).trim().split('\n').map(JSON.parse);valid[a]=await Promise.all([0,128,256].map(async n=>(await read(path.join(run,`outputs/valid_step_${String(n).padStart(4,'0')}.json`))).loss));}
tr.getRange('A5:J260').values=logs.random_matched.map((a,i)=>{const b=logs.targeted[i];if(a.step!==b.step||a.supervised_tokens!==b.supervised_tokens)throw Error('Matched step/token mismatch');return[a.step,a.supervised_tokens,a.loss,b.loss,a.gradient_norm_before_clip,b.gradient_norm_before_clip,a.seconds,b.seconds,a.peak_metal_gb,b.peak_metal_gb];});tr.getRange('A5:N260').format={...body,rowHeight:23};tr.getRange('A:N').format.columnWidth=16;tr.getRange('C5:N260').setNumberFormat('0.0000');
tr.getRange('M5:N260').formulas=Array.from({length:256},(_,i)=>{const r=i+5;return[`=B${r}*C${r}`,`=B${r}*D${r}`];});
tr.getRange('K5:L260').formulas=Array.from({length:256},(_,i)=>{const r=i+5,s=Math.max(5,r-31);return[`=SUM(M${s}:M${r})/SUM(B${s}:B${r})`,`=SUM(N${s}:N${r})/SUM(B${s}:B${r})`];});
tr.getRange('P4:R4').values=[['验证节点','随机验证loss','复杂验证loss']];tr.getRange('P4:R4').format=header;tr.getRange('P5:R7').values=[0,128,256].map((n,i)=>[n,valid.random_matched[i],valid.targeted[i]]);tr.getRange('P:R').format.columnWidth=19;tr.getRange('Q5:R7').setNumberFormat('0.00000');tr.freezePanes.freezeRows(4);
for(const[cols,label,start,end,fmt]of [[['A4:A260','K4:K260','L4:L260'],'训练损失：监督token加权','P11','Z27','0.00'],[['P4:P7','Q4:Q7','R4:R7'],'原开发集验证损失','P30','Z46','0.000'],[['A4:A260','E4:E260','F4:F260'],'裁剪前梯度范数','P49','Z65','0.0'],[['A4:A260','I4:I260','J4:J260'],'累计Metal内存峰值 GB','P68','Z84','0.0']]){
  const chart=tr.charts.add('line',cols.map(x=>tr.getRange(x)));chart.title=label;chart.titleTextStyle.typeface=font;chart.titleTextStyle.fontSize=13;chart.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};chart.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};chart.yAxis={numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};chart.series.items[0].fill='#2D5278';chart.series.items[1].fill='#B4872A';chart.setPosition(start,end);
}
for(const[si,split,n,table]of [[2,'dev200',200,'ReplayDevReview'],[3,'regression300',300,'ReplayRegressionReview']]){
 const sh=sheets[si],rows=await read(path.join(report,split+'.comparison.json'));if(rows.length!==n)throw Error('Population count');
 title(sh,split==='dev200'?'回放开发集逐条对照':'回放旧测试逐条对照','I列填写偏好，J列自由评价；保留全文，结构提示需要结合上下文判断。');
 sh.getRange('A4:R4').values=[['序号','英文原文','项目参考','未回放GRPO','随机匹配回放','复杂变量回放','原SFT','DeepSeek第1轮','偏好','我的评价','随机COMET','复杂COMET','复杂减随机','结构待审系统','条目ID','分组ID','DS十轮逐条COMET均值','文本模块']];sh.getRange('A4:R4').format=header;
 const matrix=rows.map((r,i)=>[i+1,r.source,r.reference,r.translations.G_parent,r.translations.random_matched,r.translations.targeted,r.translations.SFT_S,r.translations.DS_01,null,null,r.COMET.random_matched,r.COMET.targeted,null,Object.entries(r.checks).filter(([,f])=>f.syntax_review_flags.length).map(([k])=>k).join(', '),r.segment_id,r.group_id,Array.from({length:10},(_,j)=>r.COMET[`DS_${String(j+1).padStart(2,'0')}`]).reduce((a,b)=>a+b,0)/10,r.module]);
 sh.getRange(`A5:R${n+4}`).values=matrix.map(r=>r.map(literal));sh.getRange(`M5:M${n+4}`).formulas=rows.map((_,i)=>[`=IF(COUNT(K${i+5}:L${i+5})=2,L${i+5}-K${i+5},"")`]);sh.getRange(`A5:R${n+4}`).format={...body,rowHeight:140};
 sh.getRange('A:A').format.columnWidth=7;sh.getRange('B:H').format.columnWidth=44;sh.getRange('I:I').format.columnWidth=19;sh.getRange('J:J').format.columnWidth=44;sh.getRange('K:M').format.columnWidth=18;sh.getRange('N:P').format.columnWidth=29;sh.getRange('Q:R').format.columnWidth=24;sh.getRange(`K5:M${n+4}`).setNumberFormat('0.00000');sh.getRange(`Q5:Q${n+4}`).setNumberFormat('0.00000');sh.getRange(`I5:J${n+4}`).format.fill='#FFF2CC';
 sh.getRange(`I5:I${n+4}`).dataValidation={rule:{type:'list',values:['未回放GRPO','随机回放','复杂回放','原SFT','DeepSeek','并列','均需修改']}};sh.tables.add(`A4:R${n+4}`,true,table);sh.freezePanes.freezeRows(4);
 matrix.forEach((r,i)=>{const m=Math.max(...r.slice(1,8).map(t=>String(t).split('\n').reduce((n,s)=>n+Math.max(1,Math.ceil([...s].reduce((a,c)=>a+(c.codePointAt(0)>255?14:7),0)/320)),0)));sh.getRange(`A${i+5}:R${i+5}`).format.rowHeight=Math.min(405,Math.max(140,m*16+24));});
}
await fs.writeFile(path.join(dir,'workbook-inspection.ndjson'),(await wb.inspect({kind:'table',range:names[0]+'!A4:H21',include:'values,formulas',tableMaxRows:18,tableMaxCols:8,maxChars:5500})).ndjson);
await fs.writeFile(path.join(dir,'workbook-formula-scan.ndjson'),(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}})).ndjson);
for(const[sh,range,file]of [[names[0],'A1:H21','replay-results.png'],[names[0],'A25:H40','replay-intervals.png'],[names[1],'A1:N8','replay-training-table.png'],[names[1],'P11:Z27','replay-loss.png'],[names[1],'P30:Z46','replay-valid-loss.png'],[names[1],'P49:Z65','replay-gradient.png'],[names[1],'P68:Z84','replay-memory.png'],[names[2],'A1:H6','replay-dev.png'],[names[3],'A1:H6','replay-regression.png'],[names[3],'I4:R6','replay-notes.png']])await render(sh,range,file);
await(await SpreadsheetFile.exportXlsx(wb)).save(staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User edited original workbook during staging');await preserveViews();
const r={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,sheets:before.sheets.length+4,charts:before.charts+4,appended_new_model_translations:1000,new_manual_cells:1000,old_sheets_untouched:true};await write(receipt,r);console.log(JSON.stringify(r));
