import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';

const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.literal-weight-staging.xlsx');
const report=path.join(root,'reports/literal-weight-20260928');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const names=['片段加权结果','片段加权训练','片段加权开发逐条','片段加权回归逐条'];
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
  const backup=path.join(parent,'.backups','literal-weight-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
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
const summary=await read(path.join(report,'summary.json')),config=await read(path.join(root,'configs/literal_weight_v2_20260928.json'));
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:40};
const sheets=names.map(n=>wb.worksheets.add(n));for(const s of sheets)s.showGridLines=false;
function title(s,t,sub){s.getRange('A1').values=[[t]];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};s.getRange('A2').values=[[sub]];s.getRange('A2').format={font:{name:font,size:11},rowHeight:28};}
function literal(t){return typeof t==='string'&&t.startsWith('=')?"'"+t:t;}
const systems=['SFT_S','G_parent','old_random_replay','old_targeted_replay','uniform','weighted'];
const labels=['原SFT','未回放GRPO','旧随机回放','旧复杂回放','新普通损失','新片段加权'];
const ss=sheets[0];ss.getRange('A1:H60').format={...body,rowHeight:29};ss.getRange('A:A').format.columnWidth=27;ss.getRange('B:D').format.columnWidth=17;ss.getRange('E:H').format.columnWidth=19;
title(ss,'同数据片段加权对照','同一GRPO起点、同256条、同学习率2.5e-6；只比较片段损失权重1与2。');ss.getRange('A1:H1').merge();ss.getRange('A2:H2').merge();
for(const[split,start]of [['dev200',4],['regression300',17]]){
 const d=summary.splits[split];ss.getRange(`A${start}:H${start}`).values=[[split==='dev200'?'开发集200条':'已暴露回归300条','COMET','BLEU','chrF','长度截止','空输出','结构待审条数','大规模变量重复']];ss.getRange(`A${start}:H${start}`).format=header;
 ss.getRange(`A${start+1}:H${start+6}`).values=systems.map((k,i)=>[labels[i],...['COMET','BLEU','chrF'].map(m=>d.metrics[m][k]),...['caps','empty','syntax_review_candidates','large_dynamic_repetition'].map(m=>d.diagnostics[k][m])]);
 ss.getRange(`A${start+7}:H${start+7}`).values=[['DeepSeek十轮均值',...['COMET','BLEU','chrF'].map(m=>d.comparisons[m].DeepSeek10_mean),null,null,null,null]];
 ss.getRange(`B${start+1}:B${start+7}`).setNumberFormat('0.00000');ss.getRange(`C${start+1}:D${start+7}`).setNumberFormat('0.000');ss.getRange(`A${start+1}:H${start+7}`).format.rowHeight=30;
}
ss.getRange('A29:H29').merge();ss.getRange('A29').values=[['开发集规则筛选：'+(summary.dev_selection.provisional_candidate?labels[systems.indexOf(summary.dev_selection.provisional_candidate)]:'没有端点通过全部门槛')]];
ss.getRange('A30:H30').merge();ss.getRange('A30').values=[['门槛：COMET、BLEU点值均不低于未回放GRPO；完整评分，无截止/空输出/大重复；结构待审数量不增加。']];ss.getRange('A30:H30').format.rowHeight=42;
ss.getRange('A31:H31').merge();ss.getRange('A31').values=[['开发选择在回归生成前固定。回归结果不参与重新选点，未打开challenge。']];
ss.getRange('A33:F33').values=[['人群','比较项','指标','差值','95%下限','95%上限']];ss.getRange('A33:F33').format=header;
const endpoints=['uniform','weighted'];
ss.getRange('A34:F49').values=['dev200','regression300'].flatMap(split=>endpoints.flatMap(k=>['DeepSeek10',k==='uniform'?'G_parent':'uniform'].flatMap(control=>['COMET','BLEU'].map(metric=>{const v=summary.splits[split].comparisons[metric].pairs[k+'_minus_'+control];const label=k==='uniform'?'普通损失':'片段加权';return[split==='dev200'?'开发集':'暴露回归',label+'−'+(control==='DeepSeek10'?'DeepSeek十轮':control==='uniform'?'普通损失':'GRPO起点'),metric,v.delta,...(v.ci95??[null,null])];}))));ss.getRange('D34:F49').setNumberFormat('0.00000');ss.getRange('A34:F49').format.rowHeight=42;

const notes=[[52,'区间：文本分组配对重采样2000次，DeepSeek轮次同时重采样；重复探索后仅作描述，不构成最终胜出。'],[53,'新两组完全相同的256条、顺序、256更新与8732监督token；旧回放仅作背景对照。'],[54,'全1权重损失与原训练代码的496个梯度完全相同；权重2产生非零变化，重置与保存重载已实测。'],[55,'COMET空白表示整组未能完整评分；保留超容量全文，没有删除句子后再算均分。'],[56,'结构规则数量是待审线索。各逐条表L列选偏好、M列写评价，人工评价尚未完成。'],[57,'来源：literal-weight-20260928与replay-pilot-20260927的完整输出、评分、轨迹审计。']];
for(const[r,t]of notes){ss.getRange(`A${r}:H${r}`).merge();ss.getRange('A'+r).values=[[t]];ss.getRange(`A${r}:H${r}`).format.rowHeight=36;}
ss.getRange('A58:H58').merge();ss.getRange('A58').values=[['数字、变量与图标完整性仍需结合上下文核对，不等同于角色关系正确或语句自然。']];ss.getRange('A58:H58').format.rowHeight=36;
ss.getRange('A59:H59').merge();ss.getRange('A59').values=[[summary.splits.dev200.weighting_contrast.numerical_gate_pass?'加权在开发集满足数值门槛，仍需核对案例；回归不重新选点。':'加权未满足开发集预登记数值门槛，保留完整负结果。']];ss.getRange('A59:H59').format.rowHeight=36;
ss.getRange('A60:H60').merge();ss.getRange('A60').values=[['模型复核反例：backfires（反噬）被加权组漏成“法术效果非常惊人”，COMET反升约0.02180。此为模型分析，未代填人工评价。']];ss.getRange('A60:H60').format.rowHeight=46;
const tr=sheets[1];title(tr,'片段加权训练轨迹','两臂各256步、8732监督token；训练目标不同，统一用普通验证loss作比较。');tr.getRange('A1:N1').merge();tr.getRange('A2:N2').merge();
tr.getRange('A4:O4').values=[['更新步','监督token','普通loss','加权loss','普通梯度范数','加权梯度范数','普通耗时秒','加权耗时秒','普通峰值GB','加权峰值GB','普通32步损失','加权32步损失','普通损失分子','片段损失分子','加权组损失分母']];tr.getRange('A4:O4').format=header;
const logs={},valid={};for(const a of ['uniform','weighted']){const run=path.join(root,config.arms[a].run),old=path.join(root,config.arms[a].initial_loss_reference_run);logs[a]=(await fs.readFile(path.join(run,'logs/train_steps.jsonl'),'utf8')).trim().split('\n').map(JSON.parse);valid[a]=await Promise.all([0,128,256].map(async n=>(await read(path.join(run,`outputs/valid_step_${String(n).padStart(4,'0')}.json`))).loss));}
tr.getRange('A5:J260').values=logs.uniform.map((a,i)=>{const b=logs.weighted[i];if(a.step!==b.step||a.supervised_tokens!==b.supervised_tokens)throw Error('Trajectory mismatch');return[a.step,a.supervised_tokens,a.loss,b.loss,a.gradient_norm_before_clip,b.gradient_norm_before_clip,a.seconds,b.seconds,a.peak_metal_gb,b.peak_metal_gb];});tr.getRange('A5:O260').format={...body,rowHeight:23};tr.getRange('A:O').format.columnWidth=16;tr.getRange('C5:O260').setNumberFormat('0.0000');
tr.getRange('O5:O260').values=logs.weighted.map(r=>[r.loss_weight_sum]);
tr.getRange('M5:N260').formulas=Array.from({length:256},(_,i)=>{const r=i+5;return[`=B${r}*C${r}`,`=O${r}*D${r}`];});tr.getRange('K5:L260').formulas=Array.from({length:256},(_,i)=>{const r=i+5,s=Math.max(5,r-31);return[`=SUM(M${s}:M${r})/SUM(B${s}:B${r})`,`=SUM(N${s}:N${r})/SUM(O${s}:O${r})`];});
tr.getRange('P4:R4').values=[['验证节点档位','普通验证loss','加权验证loss']];tr.getRange('P4:R4').format=header;tr.getRange('P5:R7').values=[0,128,256].map((n,i)=>[String(n)+'步',valid.uniform[i],valid.weighted[i]]);tr.getRange('P:R').format.columnWidth=19;tr.getRange('Q5:R7').setNumberFormat('0.00000');tr.freezePanes.freezeRows(4);tr.getRange('P9:Z9').merge();tr.getRange('P9').values=[['验证节点0/128/256等距；终点固定256，没有根据验证结果重新选点。']];
for(const[cols,label,start,end,fmt]of [[['A4:A260','K4:K260','L4:L260'],'训练目标：按各自损失分母加权','P11','Z27','0.00'],[['P4:P7','Q4:Q7','R4:R7'],'开发200条验证损失','P30','Z46','0.000'],[['A4:A260','E4:E260','F4:F260'],'裁剪前梯度范数','P49','Z65','0.0'],[['A4:A260','I4:I260','J4:J260'],'累计Metal内存峰值 GB','P68','Z84','0.0']]){
 const chart=tr.charts.add('line',cols.map(x=>tr.getRange(x)));chart.title=label;chart.titleTextStyle.typeface=font;chart.titleTextStyle.fontSize=13;chart.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};chart.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};chart.yAxis={numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};chart.series.items[0].fill='#2D5278';chart.series.items[1].fill='#B4872A';chart.setPosition(start,end);
}
for(const[si,split,n,table]of [[2,'dev200',200,'LiteralWeightDevReview'],[3,'regression300',300,'LiteralWeightRegressionReview']]){
 const sh=sheets[si],rows=await read(path.join(report,split+'.comparison.json'));if(rows.length!==n)throw Error('Population count');
 title(sh,split==='dev200'?'低学习率开发集逐条对照':'低学习率暴露回归逐条对照','L列填写偏好，M列自由评价；保留完整译文，规则提示不能直接当作错误。');sh.getRange('A1:K1').merge();sh.getRange('A2:K2').merge();
 sh.getRange('A4:V4').values=[['序号','英文原文','项目参考','未回放GRPO','原SFT','旧随机回放','新普通损失','旧复杂回放','新片段加权','DeepSeek第1轮','结构待审系统','偏好','我的评价','SFT COMET','旧随机 COMET','新普通 COMET','旧复杂 COMET','新加权 COMET','DeepSeek第1轮 COMET','条目ID','分组ID','文本模块']];sh.getRange('A4:V4').format=header;
 const order=['G_parent','SFT_S','old_random_replay','uniform','old_targeted_replay','weighted','DS_01'];const csorder=order.slice(1);
 const matrix=rows.map((r,i)=>[i+1,r.source,r.reference,...order.map(k=>r.translations[k]),Object.entries(r.checks).filter(([k,f])=>order.includes(k)&&f.syntax_review_flags.length).map(([k])=>k).join(', '),null,null,...csorder.map(k=>r.COMET[k]),r.segment_id,r.group_id,r.module]);sh.getRange(`A5:V${n+4}`).values=matrix.map(r=>r.map(literal));sh.getRange(`A5:V${n+4}`).format={...body,rowHeight:140};
 sh.getRange('A:A').format.columnWidth=7;sh.getRange('B:J').format.columnWidth=44;sh.getRange('K:K').format.columnWidth=25;sh.getRange('L:L').format.columnWidth=22;sh.getRange('M:M').format.columnWidth=44;sh.getRange('N:S').format.columnWidth=18;sh.getRange('T:V').format.columnWidth=29;sh.getRange(`N5:S${n+4}`).setNumberFormat('0.00000');sh.getRange(`L5:M${n+4}`).format.fill='#FFF2CC';sh.getRange(`L5:L${n+4}`).dataValidation={rule:{type:'list',values:['未回放GRPO','原SFT','旧随机回放','新普通损失','旧复杂回放','新片段加权','DeepSeek','并列','均需修改']}};sh.tables.add(`A4:V${n+4}`,true,table);sh.freezePanes.freezeRows(4);
 matrix.forEach((r,i)=>{const m=Math.max(...r.slice(1,10).map(t=>String(t).split('\n').reduce((n,s)=>n+Math.max(1,Math.ceil([...s].reduce((a,c)=>a+(c.codePointAt(0)>255?14:7),0)/320)),0)));sh.getRange(`A${i+5}:V${i+5}`).format.rowHeight=Math.min(405,Math.max(140,m*16+24));});
}

await fs.writeFile(path.join(dir,'workbook-inspection.ndjson'),(await wb.inspect({kind:'table',range:names[0]+'!A4:H26',include:'values,formulas',tableMaxRows:23,tableMaxCols:8,maxChars:5500})).ndjson);
await fs.writeFile(path.join(dir,'workbook-formula-scan.ndjson'),(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}})).ndjson);
for(const[sh,range,file]of [[names[0],'A1:H14','literal-dev-results.png'],[names[0],'A17:H31','literal-reg-results.png'],[names[0],'A33:F49','literal-intervals.png'],[names[0],'A52:H60','literal-caveats.png'],[names[1],'A1:O8','literal-training-table.png'],[names[1],'P11:Z27','literal-loss.png'],[names[1],'P30:Z46','literal-valid-loss.png'],[names[1],'P49:Z65','literal-gradient.png'],[names[1],'P68:Z84','literal-memory.png'],[names[2],'B4:F6','literal-dev.png'],[names[3],'F4:J6','literal-regression.png'],[names[3],'L4:V6','literal-notes.png']])await render(sh,range,file);
await(await SpreadsheetFile.exportXlsx(wb)).save(staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User edited original workbook during staging');await preserveViews();
const r={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,sheets:before.sheets.length+4,charts:before.charts+4,appended_new_model_translations:1000,new_manual_cells:1000,old_sheets_untouched:true};await write(receipt,r);console.log(JSON.stringify(r));
