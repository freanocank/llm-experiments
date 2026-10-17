import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';

const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.dpo-retention-staging.xlsx');
const report=path.join(root,'reports/dpo-retention-20260929-v2');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const names=['原译保持结果','原译保持训练','原译保持开发逐条','原译保持回归逐条'];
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
  const backup=path.join(parent,'.backups','dpo-retention-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
  await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
if(process.argv.includes('--verify-saved')){
  const r=await read(receipt),b=await fs.readFile(staged);if(digest(b)!==r.staged_sha256)throw Error('Staged hash changed');
  const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
  for(const[range,name]of [['X11:AH27','dpo-loss'],['X30:AH46','nll-loss'],['X49:AH65','valid-loss'],['X68:AH84','gradient'],['X87:AH103','memory'],['X106:AH122','margin']]){
    const blob=await saved.render({sheetName:names[1],range,scale:1,format:'png'});await fs.writeFile(path.join(dir,`saved-${name}.png`),new Uint8Array(await blob.arrayBuffer()));
  }
  await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:6,utc:new Date().toISOString()});
  console.log('SAVED_WORKBOOK_REIMPORTED_AND_CHARTS_RENDERED');process.exit(0);
}

const sourceSHA=digest(await fs.readFile(input));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
async function render(sheet,range,file){const b=await wb.render({sheetName:sheet,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--inspect')){
 await render('语义偏好结果','A1:H14','before-summary.png');await render('语义偏好回归逐条','L4:V6','before-review.png');
 await write(path.join(dir,'workbook-before.json'),{source_sha256:sourceSHA,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)});console.log('INSPECTED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --inspect, --stage, --verify-saved or --commit');
const before=await read(path.join(dir,'workbook-before.json'));
if(before.source_sha256!==sourceSHA||names.some(n=>wb.worksheets.items.some(s=>s.name===n)))throw Error('Source changed or sheets already exist');
const audit=await read(path.join(report,'independent-audit.json'));
if(audit.status!=='PASS'||digest(await fs.readFile(audit.summary.path))!==audit.summary.sha256)throw Error('Scientific audit changed');
const summary=await read(path.join(report,'summary.json')),config=await read(path.join(root,'configs/dpo_retention_v2_20260929.json'));
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:40};
const sheets=names.map(n=>wb.worksheets.add(n));for(const s of sheets)s.showGridLines=false;
function title(s,t,sub){s.getRange('A1').values=[[t]];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};s.getRange('A2').values=[[sub]];s.getRange('A2').format={font:{name:font,size:11},rowHeight:32};}
function literal(t){return typeof t==='string'&&t.startsWith('=')?"'"+t:t;}
const systems=['SFT_S','G_parent','old_random_replay','old_targeted_replay','sft','dpo','anchored'];
const labels=['较强SFT','GRPO起点','旧随机回放','旧复杂回放','27条正例SFT','纯DPO','DPO＋原译保持'];
const ss=sheets[0];ss.getRange('A1:H64').format={...body,rowHeight:30};ss.getRange('A:A').format.columnWidth=28;ss.getRange('B:D').format.columnWidth=17;ss.getRange('E:H').format.columnWidth=19;
title(ss,'DPO原译保持对照','同27对、同父模型、同54步、1e-6；唯一目标变化为原译平均NLL权重0→1。');ss.getRange('A1:H1').merge();ss.getRange('A2:H2').merge();
for(const[split,start]of [['dev200',4],['regression300',18]]){
 const d=summary.splits[split];ss.getRange(`A${start}:H${start}`).values=[[split==='dev200'?'开发集200条':'已暴露回归300条','COMET','BLEU','chrF','长度截止','空输出','结构待审条数','大规模变量重复']];ss.getRange(`A${start}:H${start}`).format=header;
 ss.getRange(`A${start+1}:H${start+7}`).values=systems.map((k,i)=>[labels[i],...['COMET','BLEU','chrF'].map(m=>d.metrics[m][k]),...['caps','empty','syntax_review_candidates','large_dynamic_repetition'].map(m=>d.diagnostics[k][m])]);
 ss.getRange(`A${start+8}:H${start+8}`).values=[['DeepSeek十轮均值',...['COMET','BLEU','chrF'].map(m=>d.comparisons[m].DeepSeek10_mean),null,null,null,null]];
 ss.getRange(`B${start+1}:B${start+8}`).setNumberFormat('0.00000');ss.getRange(`C${start+1}:D${start+8}`).setNumberFormat('0.000');
}
for(const[r,t]of [[29,'开发筛选：'+(summary.dev_selection.provisional_candidate?'组合目标通过既定点值门槛':'没有端点通过全部门槛')],
[30,'门槛包括COMET、BLEU不低于父模型，无截止/空输出/大重复，结构待审数不增加；并非统计等效性证明。'],
[31,'终点预先固定54步，27步仅诊断；开发决定在回归生成前冻结。'],
[32,'纯DPO重放每步损失/梯度范数、27/54全部adapter与Adam张量精确一致，因此复用旧译文与分数。']]){ss.getRange(`A${r}:H${r}`).merge();ss.getRange('A'+r).values=[[t]];ss.getRange(`A${r}:H${r}`).format.rowHeight=42;}
ss.getRange('A34:F34').values=[['人群','比较项','指标','差值','95%下限','95%上限']];ss.getRange('A34:F34').format=header;
const contrasts=['dpo','sft','DeepSeek10'];
ss.getRange('A35:F46').values=['dev200','regression300'].flatMap(split=>contrasts.flatMap(control=>['COMET','BLEU'].map(metric=>{const v=summary.splits[split].comparisons[metric].pairs['anchored_minus_'+control];return[split==='dev200'?'开发集':'暴露回归','组合−'+({dpo:'纯DPO',sft:'正例SFT',DeepSeek10:'DeepSeek十轮'}[control]),metric,v.delta,...(v.ci95??[null,null])];})));ss.getRange('D35:F46').setNumberFormat('0.00000');ss.getRange('A35:F46').format.rowHeight=40;
const notes=[
'区间为文本组配对重采样2000次；DeepSeek同时重采样轮次。开发与回归都已曝光，不能作为新独立确认。',
'两组各54步，3056正例token＋3032负例token；原译/历史负例没有改写，不新增合成文本。',
'DPO用回答logp总和，原译项用token平均NLL。alpha=1不表示实际训练影响各占一半。',
'原译可能有错误，保持约束也可能固化错误；27对助手筛选不是人工金标，训练拟合不是泛化证据。',
'首版组合梯度探针失败，正式更新0步。v2分项求梯度再相加，原容差不变；重置、重载与全文审计已完成。',
'COMET空白表示整组无法完整评分，全文和BLEU/chrF仍保留，不截断、不删句平均。',
'逐条页L列选偏好，M列写评价；所有人工输入格为空，旧工作表与人工笔记保持原样。',
'来源：dpo-retention-20260929-v2全量输出与独立审计；semantic-dpo-20260928-v2冻结对照。',
'方法：https://huggingface.co/docs/trl/v0.28.0/en/dpo_trainer#rpo-loss',
'本地MLX改编DPO＋chosen NLL，不是论文完整复现。没有新增API、下载或challenge评测。'];
for(let i=0;i<notes.length;i++){const r=49+i;ss.getRange(`A${r}:H${r}`).merge();ss.getRange('A'+r).values=[[notes[i]]];ss.getRange(`A${r}:H${r}`).format.rowHeight=40;}
const tr=sheets[1];title(tr,'DPO原译保持训练轨迹','DPO项、原译NLL分开展示；两组相同样本顺序，验证loss基于相同200条。');tr.getRange('A1:V1').merge();tr.getRange('A2:V2').merge();tr.getRange('A:V').format.columnWidth=17;
tr.getRange('A4:O4').values=[['更新步','原译token','纯DPO总损失','组合总损失','纯DPO梯度','组合梯度','纯DPO秒','组合秒','纯DPO峰值GB','组合峰值GB','纯DPO项9步均值','组合DPO项9步均值','组合NLL9步加权均值','组合margin','纯DPO margin']];tr.getRange('A4:O4').format=header;
const logs={},valid={};for(const a of ['dpo_control','anchored']){const run=path.join(root,config.arms[a].run);logs[a]=(await fs.readFile(path.join(run,'logs/train_steps.jsonl'),'utf8')).trim().split('\n').map(JSON.parse);valid[a]=await Promise.all([0,27,54].map(async n=>(await read(path.join(run,`outputs/valid_step_${String(n).padStart(4,'0')}.json`))).loss));}
tr.getRange('A5:J58').values=logs.dpo_control.map((a,i)=>{const b=logs.anchored[i];if(a.step!==b.step||a.segment_id!==b.segment_id)throw Error('Order mismatch');return[a.step,a.chosen_tokens,a.loss,b.loss,a.gradient_norm_before_clip,b.gradient_norm_before_clip,a.seconds,b.seconds,a.peak_metal_gb,b.peak_metal_gb];});tr.getRange('A5:V58').format={...body,rowHeight:24};tr.getRange('C5:V58').setNumberFormat('0.0000');
tr.getRange('N5:O58').values=logs.anchored.map((r,i)=>[r.preference_margin,logs.dpo_control[i].preference_margin]);
tr.getRange('S4:V4').values=[['组合DPO原始项','组合NLL原始项','纯DPO NLL原始项','纯DPO NLL9步加权均值']];tr.getRange('S4:V4').format=header;
tr.getRange('S5:U58').values=logs.anchored.map((r,i)=>[r.dpo_component,r.chosen_NLL,logs.dpo_control[i].chosen_NLL]);
for(let i=0;i<54;i++){const r=i+5,s=Math.max(5,r-8);tr.getRange(`K${r}:M${r}`).formulas=[[`=AVERAGE(C${s}:C${r})`,`=AVERAGE(S${s}:S${r})`,`=SUMPRODUCT(T${s}:T${r},B${s}:B${r})/SUM(B${s}:B${r})`]];tr.getRange('V'+r).formulas=[[`=SUMPRODUCT(U${s}:U${r},B${s}:B${r})/SUM(B${s}:B${r})`]];}
tr.getRange('P4:R4').values=[['验证节点','纯DPO验证loss','组合验证loss']];tr.getRange('P4:R4').format=header;tr.getRange('P5:R7').values=[0,27,54].map((n,i)=>[n+'步',valid.dpo_control[i],valid.anchored[i]]);tr.getRange('Q5:R7').setNumberFormat('0.00000');tr.freezePanes.freezeRows(4);
for(const[cols,label,start,end,fmt]of [[['A4:A58','K4:K58','L4:L58'],'DPO项：9步均值','X11','AH27','0.000'],[['A4:A58','V4:V58','M4:M58'],'原译NLL：9步token加权均值','X30','AH46','0.000'],[['P4:P7','Q4:Q7','R4:R7'],'全200条原生验证loss','X49','AH65','0.000'],[['A4:A58','E4:E58','F4:F58'],'裁剪前梯度范数','X68','AH84','0.0'],[['A4:A58','I4:I58','J4:J58'],'累计Metal内存峰值 GB','X87','AH103','0.0'],[['A4:A58','O4:O58','N4:N58'],'更新前训练偏好margin','X106','AH122','0.00']]){
 const chart=tr.charts.add('line',cols.map(x=>tr.getRange(x)));chart.title=label;chart.titleTextStyle.typeface=font;chart.titleTextStyle.fontSize=13;chart.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};chart.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};chart.yAxis={numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};chart.series.items.forEach((s,i)=>s.fill=i===1?'#B4872A':'#2D5278');chart.setPosition(start,end);
}
for(const[si,split,n,table]of [[2,'dev200',200,'RetentionDevReview'],[3,'regression300',300,'RetentionRegressionReview']]){
 const sh=sheets[si],rows=await read(path.join(report,split+'.comparison.json'));if(rows.length!==n)throw Error('Population');
 title(sh,split==='dev200'?'原译保持开发集逐条':'原译保持暴露回归逐条','L列选偏好，M列写评价；完整原文与译文，结构提示需要结合上下文判断。');sh.getRange('A1:R1').merge();sh.getRange('A2:R2').merge();
 sh.getRange('A4:R4').values=[['序号','英文原文','项目参考','GRPO起点','27条正例SFT','纯DPO','DPO＋原译保持','DeepSeek第1轮','纯DPO COMET','组合COMET','组合减纯DPO','偏好','我的评价','DeepSeek COMET','条目ID','分组ID','文本模块','结构待审系统']];sh.getRange('A4:R4').format=header;
 const order=['G_parent','sft','dpo','anchored','DS_01'];
 const matrix=rows.map((r,i)=>[i+1,r.source,r.reference,...order.map(k=>r.translations[k]),r.COMET.dpo,r.COMET.anchored,null,null,null,r.COMET.DS_01,r.segment_id,r.group_id,r.module,Object.entries(r.checks).filter(([k,f])=>order.includes(k)&&f.syntax_review_flags.length).map(([k])=>k).join(', ')]);
 sh.getRange(`A5:R${n+4}`).values=matrix.map(r=>r.map(literal));sh.getRange(`K5:K${n+4}`).formulas=rows.map((r,i)=>[r.COMET.dpo==null||r.COMET.anchored==null?'':`=J${i+5}-I${i+5}`]);sh.getRange(`A5:R${n+4}`).format={...body,rowHeight:140};sh.getRange('A:A').format.columnWidth=7;sh.getRange('B:H').format.columnWidth=44;sh.getRange('I:K').format.columnWidth=18;sh.getRange('L:L').format.columnWidth=23;sh.getRange('M:M').format.columnWidth=44;sh.getRange('N:N').format.columnWidth=19;sh.getRange('O:R').format.columnWidth=29;sh.getRange(`I5:K${n+4}`).setNumberFormat('0.00000');sh.getRange(`N5:N${n+4}`).setNumberFormat('0.00000');sh.getRange(`L5:M${n+4}`).format.fill='#FFF2CC';
 sh.getRange(`L5:L${n+4}`).dataValidation={rule:{type:'list',values:['GRPO起点','正例SFT','纯DPO','DPO＋原译保持','DeepSeek','并列','均需修改']}};sh.tables.add(`A4:R${n+4}`,true,table);sh.freezePanes.freezeRows(4);
 if(split==='regression300')sh.getRange('D:D').format.columnWidth=68;
 matrix.forEach((r,i)=>{const m=Math.max(...r.slice(1,8).map(t=>String(t).split('\n').reduce((n,s)=>n+Math.max(1,Math.ceil([...s].reduce((a,c)=>a+(c.codePointAt(0)>255?14:7),0)/320)),0)));sh.getRange(`A${i+5}:R${i+5}`).format.rowHeight=Math.min(405,Math.max(140,m*16+24));});
}
await fs.writeFile(path.join(dir,'workbook-inspection.ndjson'),(await wb.inspect({kind:'table',range:names[0]+'!A4:H12',include:'values,formulas',tableMaxRows:9,tableMaxCols:8,maxChars:5500})).ndjson);
await fs.writeFile(path.join(dir,'workbook-formula-scan.ndjson'),(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}})).ndjson);
for(const[sh,range,file]of [[names[0],'A1:H14','dev-results.png'],[names[0],'A18:H32','reg-results.png'],[names[0],'A34:F46','intervals.png'],[names[0],'A49:H58','caveats.png'],[names[1],'A1:O8','training-table.png'],[names[1],'X11:AH27','dpo-loss.png'],[names[1],'X30:AH46','nll-loss.png'],[names[1],'X49:AH65','valid-loss.png'],[names[1],'X68:AH84','gradient.png'],[names[1],'X87:AH103','memory.png'],[names[1],'X106:AH122','margin.png'],[names[2],'B4:H6','dev.png'],[names[3],'F4:H6','regression.png'],[names[3],'L4:R6','notes.png']])await render(sh,range,file);
await(await SpreadsheetFile.exportXlsx(wb)).save(staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User edited workbook during staging');await preserveViews();
const r={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,sheets:before.sheets.length+4,charts:before.charts+6,appended_new_model_translations:500,new_manual_cells:1000,old_sheets_untouched:true};await write(receipt,r);console.log(JSON.stringify(r));
