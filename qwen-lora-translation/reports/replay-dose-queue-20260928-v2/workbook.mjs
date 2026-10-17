import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';

const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.replay-dose-staging.xlsx');
const report=path.join(root,'reports/replay-dose-20260928-v2');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const names=['回放剂量结果','回放剂量训练','回放剂量开发逐条','回放剂量回归逐条'];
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
  const backup=path.join(parent,'.backups','replay-dose-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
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
  await render('变量回放结果','A1:G17','before-summary.png');
  await render('变量回放回归逐条','I4:P6','before-review.png');
  await write(path.join(dir,'workbook-before.json'),{source_sha256:sourceSHA,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)});
  console.log('INSPECTED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --inspect, --stage, --verify-saved or --commit');
const before=await read(path.join(dir,'workbook-before.json'));
if(before.source_sha256!==sourceSHA||names.some(n=>wb.worksheets.items.some(s=>s.name===n)))throw Error('Source changed or sheets already exist');
const audit=await read(path.join(report,'independent-audit.json'));
if(audit.status!=='PASS'||digest(await fs.readFile(audit.summary.path))!==audit.summary.sha256)throw Error('Scientific audit changed');
const summary=await read(path.join(report,'summary.json')),config=await read(path.join(root,'configs/replay_dose_20260928_v2.json'));
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:40};
const sheets=names.map(n=>wb.worksheets.add(n));for(const s of sheets)s.showGridLines=false;
function title(s,t,sub){s.getRange('A1').values=[[t]];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};s.getRange('A2').values=[[sub]];s.getRange('A2').format={font:{name:font,size:11},rowHeight:28};}
function literal(t){return typeof t==='string'&&t.startsWith('=')?"'"+t:t;}
const systems=['SFT_S','G_parent','random_matched_064','random_matched_128','random_matched_256','targeted_064','targeted_128','targeted_256'];
const labels=['原SFT','未回放GRPO','随机回放64步','随机回放128步','随机回放256步','复杂回放64步','复杂回放128步','复杂回放256步'];
const ss=sheets[0];ss.getRange('A1:H60').format={...body,rowHeight:29};ss.getRange('A:A').format.columnWidth=27;ss.getRange('B:D').format.columnWidth=17;ss.getRange('E:H').format.columnWidth=19;
title(ss,'回放剂量对照','同一GRPO起点与两种既有抽样；新增64/128步评测，256步沿用旧结果。');ss.getRange('A1:H1').merge();ss.getRange('A2:H2').merge();
for(const[split,start]of [['dev200',4],['regression300',17]]){
 const d=summary.splits[split];ss.getRange(`A${start}:H${start}`).values=[[split==='dev200'?'开发集200条':'已暴露回归300条','COMET','BLEU','chrF','长度截止','空输出','结构待审条数','大规模变量重复']];ss.getRange(`A${start}:H${start}`).format=header;
 ss.getRange(`A${start+1}:H${start+8}`).values=systems.map((k,i)=>[labels[i],...['COMET','BLEU','chrF'].map(m=>d.metrics[m][k]),...['caps','empty','syntax_review_candidates','large_dynamic_repetition'].map(m=>d.diagnostics[k][m])]);
 ss.getRange(`A${start+9}:H${start+9}`).values=[['DeepSeek十轮均值',...['COMET','BLEU','chrF'].map(m=>d.comparisons[m].DeepSeek10_mean),null,null,null,null]];
 ss.getRange(`B${start+1}:B${start+9}`).setNumberFormat('0.00000');ss.getRange(`C${start+1}:D${start+9}`).setNumberFormat('0.000');ss.getRange(`A${start+1}:H${start+9}`).format.rowHeight=30;
}
ss.getRange('A29:H29').merge();ss.getRange('A29').values=[['开发集规则筛选：'+(summary.dev_selection.provisional_candidate?labels[systems.indexOf(summary.dev_selection.provisional_candidate)]:'没有端点通过全部门槛')+'；仅为开发集候选']];
ss.getRange('A30:H30').merge();ss.getRange('A30').values=[['门槛：COMET、BLEU点值均不低于未回放GRPO；完整评分，无截止/空输出/大重复；结构待审数量不增加。']];ss.getRange('A30:H30').format.rowHeight=42;
ss.getRange('A31:H31').merge();ss.getRange('A31').values=[['通过时优先短剂量，再比较COMET和BLEU；候选仍需上下文审阅，不代表统计非劣或人工认证。']];
ss.getRange('A33:F33').values=[['人群','端点减DeepSeek十轮','指标','差值','95%下限','95%上限']];ss.getRange('A33:F33').format=header;
const endpoints=['random_matched_064','random_matched_128','targeted_064','targeted_128'];
ss.getRange('A34:F49').values=['dev200','regression300'].flatMap(split=>endpoints.flatMap(k=>['COMET','BLEU'].map(metric=>{const v=summary.splits[split].comparisons[metric].pairs[k+'_minus_DeepSeek10'];return[split==='dev200'?'开发集':'暴露回归',k,metric,v.delta,...(v.ci95??[null,null])];})));ss.getRange('D34:F49').setNumberFormat('0.00000');ss.getRange('A34:F49').format.rowHeight=38;
const notes=[[52,'区间：文本分组配对重采样2000次，DeepSeek轮次同时重采样；重复探索后仅作描述，不构成最终胜出。'],[53,'更短前缀同时减少更新次数与不同词条曝光量。两臂每一步监督token及模块匹配，输入token和耗时不相同。'],[54,'原128步验证loss此前已见。本轮在新译文生成前登记规则，回归生成前锁定开发候选。'],[55,'COMET空白表示整组未能完整评分；保留超容量全文，没有删除句子后再算均分。'],[56,'结构规则数量是待审线索。各逐条表L列选偏好、M列写评价，人工评价尚未完成。'],[57,'来源：replay-dose-20260928-v2与replay-pilot-20260927的完整输出、评分、轨迹审计。']];
for(const[r,t]of notes){ss.getRange(`A${r}:H${r}`).merge();ss.getRange('A'+r).values=[[t]];ss.getRange(`A${r}:H${r}`).format.rowHeight=36;}
ss.getRange('A58:H58').merge();ss.getRange('A58').values=[['回归反例：随机64虽正常结束，却把克隆术描述译成短重复句；复杂64仍达长度上限。短回放没有解决稳健性问题。']];ss.getRange('A58:H58').format.rowHeight=36;
ss.getRange('A59:H59').merge();ss.getRange('A59').values=[['后续候选方向：固定256条覆盖与更新步数，只降低学习率；属于待试假设，本批未执行。']];ss.getRange('A59:H59').format.rowHeight=36;
const tr=sheets[1];title(tr,'回放轨迹复现记录','两臂各重放128步；逐步loss/梯度范数及128步全部权重、Adam状态与原运行完全一致。');tr.getRange('A1:N1').merge();tr.getRange('A2:N2').merge();
tr.getRange('A4:N4').values=[['更新步','监督token','随机loss','复杂loss','随机梯度范数','复杂梯度范数','随机耗时秒','复杂耗时秒','随机峰值GB','复杂峰值GB','随机32步损失','复杂32步损失','随机加权损失','复杂加权损失']];tr.getRange('A4:N4').format=header;
const logs={},valid={};for(const a of ['random_matched','targeted']){const run=path.join(root,config.arms[a].reconstruction_run),old=path.join(root,config.arms[a].original_run);logs[a]=(await fs.readFile(path.join(run,'logs/train_steps.jsonl'),'utf8')).trim().split('\n').map(JSON.parse);valid[a]=await Promise.all([0,64,128,256].map(async n=>(await read(path.join(n===256?old:run,`outputs/valid_step_${String(n).padStart(4,'0')}.json`))).loss));}
tr.getRange('A5:J132').values=logs.random_matched.map((a,i)=>{const b=logs.targeted[i];if(a.step!==b.step||a.supervised_tokens!==b.supervised_tokens||a.loss_difference_vs_original!==0||b.loss_difference_vs_original!==0)throw Error('Trajectory mismatch');return[a.step,a.supervised_tokens,a.loss,b.loss,a.gradient_norm_before_clip,b.gradient_norm_before_clip,a.seconds,b.seconds,a.peak_metal_gb,b.peak_metal_gb];});tr.getRange('A5:N132').format={...body,rowHeight:23};tr.getRange('A:N').format.columnWidth=16;tr.getRange('C5:N132').setNumberFormat('0.0000');
tr.getRange('M5:N132').formulas=Array.from({length:128},(_,i)=>{const r=i+5;return[`=B${r}*C${r}`,`=B${r}*D${r}`];});tr.getRange('K5:L132').formulas=Array.from({length:128},(_,i)=>{const r=i+5,s=Math.max(5,r-31);return[`=SUM(M${s}:M${r})/SUM(B${s}:B${r})`,`=SUM(N${s}:N${r})/SUM(B${s}:B${r})`];});
tr.getRange('P4:R4').values=[['验证节点档位','随机验证loss','复杂验证loss']];tr.getRange('P4:R4').format=header;tr.getRange('P5:R8').values=[0,64,128,256].map((n,i)=>[String(n)+'步',valid.random_matched[i],valid.targeted[i]]);tr.getRange('P:R').format.columnWidth=19;tr.getRange('Q5:R8').setNumberFormat('0.00000');tr.freezePanes.freezeRows(4);tr.getRange('P9:Z9').merge();tr.getRange('P9').values=[['验证图按档位等距排列，256步引用旧运行；实际数值横轴见单独图件。']];
for(const[cols,label,start,end,fmt]of [[['A4:A132','K4:K132','L4:L132'],'训练损失：监督token加权','P11','Z27','0.00'],[['P4:P8','Q4:Q8','R4:R8'],'原开发集验证损失：剂量档位','P30','Z46','0.000'],[['A4:A132','E4:E132','F4:F132'],'裁剪前梯度范数','P49','Z65','0.0'],[['A4:A132','I4:I132','J4:J132'],'累计Metal内存峰值 GB','P68','Z84','0.0']]){
 const chart=tr.charts.add('line',cols.map(x=>tr.getRange(x)));chart.title=label;chart.titleTextStyle.typeface=font;chart.titleTextStyle.fontSize=13;chart.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};chart.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};chart.yAxis={numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};chart.series.items[0].fill='#2D5278';chart.series.items[1].fill='#B4872A';chart.setPosition(start,end);
}
for(const[si,split,n,table]of [[2,'dev200',200,'ReplayDoseDevReview'],[3,'regression300',300,'ReplayDoseRegressionReview']]){
 const sh=sheets[si],rows=await read(path.join(report,split+'.comparison.json'));if(rows.length!==n)throw Error('Population count');
 title(sh,split==='dev200'?'剂量开发集逐条对照':'剂量暴露回归逐条对照','L列填写偏好，M列自由评价；保留完整译文，规则提示不能直接当作错误。');sh.getRange('A1:K1').merge();sh.getRange('A2:K2').merge();
 sh.getRange('A4:W4').values=[['序号','英文原文','项目参考','未回放GRPO','随机64步','随机128步','随机256步','复杂64步','复杂128步','复杂256步','DeepSeek第1轮','偏好','我的评价','随机64 COMET','随机128 COMET','随机256 COMET','复杂64 COMET','复杂128 COMET','复杂256 COMET','结构待审系统','条目ID','分组ID','文本模块']];sh.getRange('A4:W4').format=header;
 const order=['G_parent','random_matched_064','random_matched_128','random_matched_256','targeted_064','targeted_128','targeted_256','DS_01'];const csorder=order.slice(1,7);
 const matrix=rows.map((r,i)=>[i+1,r.source,r.reference,...order.map(k=>r.translations[k]),null,null,...csorder.map(k=>r.COMET[k]),Object.entries(r.checks).filter(([k,f])=>order.includes(k)&&f.syntax_review_flags.length).map(([k])=>k).join(', '),r.segment_id,r.group_id,r.module]);sh.getRange(`A5:W${n+4}`).values=matrix.map(r=>r.map(literal));sh.getRange(`A5:W${n+4}`).format={...body,rowHeight:140};
 sh.getRange('A:A').format.columnWidth=7;sh.getRange('B:K').format.columnWidth=44;sh.getRange('L:L').format.columnWidth=22;sh.getRange('M:M').format.columnWidth=44;sh.getRange('N:S').format.columnWidth=18;sh.getRange('T:W').format.columnWidth=29;sh.getRange(`N5:S${n+4}`).setNumberFormat('0.00000');sh.getRange(`L5:M${n+4}`).format.fill='#FFF2CC';sh.getRange(`L5:L${n+4}`).dataValidation={rule:{type:'list',values:['未回放GRPO','随机64','随机128','随机256','复杂64','复杂128','复杂256','DeepSeek','并列','均需修改']}};sh.tables.add(`A4:W${n+4}`,true,table);sh.freezePanes.freezeRows(4);
 matrix.forEach((r,i)=>{const m=Math.max(...r.slice(1,11).map(t=>String(t).split('\n').reduce((n,s)=>n+Math.max(1,Math.ceil([...s].reduce((a,c)=>a+(c.codePointAt(0)>255?14:7),0)/320)),0)));sh.getRange(`A${i+5}:W${i+5}`).format.rowHeight=Math.min(405,Math.max(140,m*16+24));});
}
await fs.writeFile(path.join(dir,'workbook-inspection.ndjson'),(await wb.inspect({kind:'table',range:names[0]+'!A4:H26',include:'values,formulas',tableMaxRows:23,tableMaxCols:8,maxChars:5500})).ndjson);
await fs.writeFile(path.join(dir,'workbook-formula-scan.ndjson'),(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}})).ndjson);
for(const[sh,range,file]of [[names[0],'A1:H14','dose-dev-results.png'],[names[0],'A17:H31','dose-reg-results.png'],[names[0],'A33:F49','dose-intervals.png'],[names[1],'A1:N8','dose-training-table.png'],[names[1],'P11:Z27','dose-loss.png'],[names[1],'P30:Z46','dose-valid-loss.png'],[names[1],'P49:Z65','dose-gradient.png'],[names[1],'P68:Z84','dose-memory.png'],[names[2],'B4:F6','dose-dev.png'],[names[3],'G4:K6','dose-regression.png'],[names[3],'L4:W6','dose-notes.png']])await render(sh,range,file);
await(await SpreadsheetFile.exportXlsx(wb)).save(staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User edited original workbook during staging');await preserveViews();
const r={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,sheets:before.sheets.length+4,charts:before.charts+4,appended_new_model_translations:2000,new_manual_cells:1000,old_sheets_untouched:true};await write(receipt,r);console.log(JSON.stringify(r));
