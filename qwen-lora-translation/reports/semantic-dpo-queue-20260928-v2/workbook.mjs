import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';

const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.semantic-dpo-staging.xlsx');
const report=path.join(root,'reports/semantic-dpo-20260928-v2');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const names=['语义偏好结果','语义偏好训练','语义偏好开发逐条','语义偏好回归逐条','语义偏好训练对'];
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
  const backup=path.join(parent,'.backups','semantic-dpo-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
  await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
if(process.argv.includes('--verify-saved')){
  const r=await read(receipt),b=await fs.readFile(staged);if(digest(b)!==r.staged_sha256)throw Error('Staged hash changed');
  const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
  for(const[range,name]of [['P11:Z27','sft-loss'],['P30:Z46','dpo-loss'],['P49:Z65','valid-loss'],['P68:Z84','gradient'],['P87:Z103','memory'],['P106:Z122','margin']]){
    const blob=await saved.render({sheetName:names[1],range,scale:1,format:'png'});await fs.writeFile(path.join(dir,`saved-${name}.png`),new Uint8Array(await blob.arrayBuffer()));
  }
  await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:6,utc:new Date().toISOString()});
  console.log('SAVED_WORKBOOK_REIMPORTED_AND_CHARTS_RENDERED');process.exit(0);
}

const sourceSHA=digest(await fs.readFile(input));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
async function render(sheet,range,file){const b=await wb.render({sheetName:sheet,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--inspect')){
 await render('片段加权结果','A1:H14','before-summary.png');await render('片段加权回归逐条','L4:V6','before-review.png');
 await write(path.join(dir,'workbook-before.json'),{source_sha256:sourceSHA,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)});
 console.log('INSPECTED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --inspect, --stage, --verify-saved or --commit');
const before=await read(path.join(dir,'workbook-before.json'));
if(before.source_sha256!==sourceSHA||names.some(n=>wb.worksheets.items.some(s=>s.name===n)))throw Error('Source changed or sheets already exist');
const audit=await read(path.join(report,'independent-audit.json'));
if(audit.status!=='PASS'||digest(await fs.readFile(audit.summary.path))!==audit.summary.sha256)throw Error('Scientific audit changed');
const summary=await read(path.join(report,'summary.json')),config=await read(path.join(root,'configs/semantic_dpo_v2_20260928.json'));
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:40};
const sheets=names.map(n=>wb.worksheets.add(n));for(const s of sheets)s.showGridLines=false;
function title(s,t,sub){s.getRange('A1').values=[[t]];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};s.getRange('A2').values=[[sub]];s.getRange('A2').format={font:{name:font,size:11},rowHeight:28};}
function literal(t){return typeof t==='string'&&t.startsWith('=')?"'"+t:t;}
const systems=['SFT_S','G_parent','old_random_replay','old_targeted_replay','sft','dpo'];
const labels=['较强SFT','GRPO起点','旧随机回放','旧复杂回放','27条正例SFT','27对DPO'];
const ss=sheets[0];ss.getRange('A1:H63').format={...body,rowHeight:29};ss.getRange('A:A').format.columnWidth=27;ss.getRange('B:D').format.columnWidth=17;ss.getRange('E:H').format.columnWidth=19;
title(ss,'真实语料语义偏好对照','同一GRPO起点、相同27条、各54步、学习率1e-6；比较只学原译与DPO。');ss.getRange('A1:H1').merge();ss.getRange('A2:H2').merge();
for(const[split,start]of [['dev200',4],['regression300',17]]){
 const d=summary.splits[split];ss.getRange(`A${start}:H${start}`).values=[[split==='dev200'?'开发集200条':'已暴露回归300条','COMET','BLEU','chrF','长度截止','空输出','结构待审条数','大规模变量重复']];ss.getRange(`A${start}:H${start}`).format=header;
 ss.getRange(`A${start+1}:H${start+6}`).values=systems.map((k,i)=>[labels[i],...['COMET','BLEU','chrF'].map(m=>d.metrics[m][k]),...['caps','empty','syntax_review_candidates','large_dynamic_repetition'].map(m=>d.diagnostics[k][m])]);
 ss.getRange(`A${start+7}:H${start+7}`).values=[['DeepSeek十轮均值',...['COMET','BLEU','chrF'].map(m=>d.comparisons[m].DeepSeek10_mean),null,null,null,null]];
 ss.getRange(`B${start+1}:B${start+7}`).setNumberFormat('0.00000');ss.getRange(`C${start+1}:D${start+7}`).setNumberFormat('0.000');ss.getRange(`A${start+1}:H${start+7}`).format.rowHeight=30;
}
for(const[r,t]of [[29,'开发集规则筛选：'+(summary.dev_selection.provisional_candidate?labels[systems.indexOf(summary.dev_selection.provisional_candidate)]:'没有端点通过全部门槛')],
 [30,'门槛：COMET、BLEU点值均不低于GRPO起点；完整评分，无截止/空输出/大重复；结构待审数量不增加。'],
 [31,'两组固定54步，27步仅作loss诊断；开发结论先冻结，再生成回归译文，回归不重新选点。']]){ss.getRange(`A${r}:H${r}`).merge();ss.getRange('A'+r).values=[[t]];ss.getRange(`A${r}:H${r}`).format.rowHeight=r===30?42:34;}
ss.getRange('A33:F33').values=[['人群','比较项','指标','差值','95%下限','95%上限']];ss.getRange('A33:F33').format=header;
ss.getRange('A34:F49').values=['dev200','regression300'].flatMap(split=>['sft','dpo'].flatMap(k=>['DeepSeek10',k==='sft'?'G_parent':'sft'].flatMap(control=>['COMET','BLEU'].map(metric=>{const v=summary.splits[split].comparisons[metric].pairs[k+'_minus_'+control];return[split==='dev200'?'开发集':'暴露回归',(k==='sft'?'正例SFT':'DPO')+'−'+(control==='DeepSeek10'?'DeepSeek十轮':control==='sft'?'正例SFT':'GRPO起点'),metric,v.delta,...(v.ci95??[null,null])];}))));ss.getRange('D34:F49').setNumberFormat('0.00000');ss.getRange('A34:F49').format.rowHeight=42;
const notes=[[52,'区间：文本组配对重采样2000次，DeepSeek轮次同时重采样；开发与回归均已曝光，不能作为新的独立确认。'],
[53,'144条风险富集候选由助手核对，接受27对；原译不改，负例来自历史输出。不是人工真值或语料错误率统计。'],
[54,'两组各54步、3056正例token；DPO另优化3032负例token。相同条目与更新次数，不是相同计算量。'],
[55,'训练统一FP32可求导路径，参考概率固定；原生混合精度推理保持不变。首次探针失败和修正均已留档。'],
[56,'COMET空白表示整组无法完整评分。完整文本保留，不截断，不删除句子后算均分。'],
[57,'逐条页L列选偏好、M列写评价。训练对页H/I列可复核助手的筛选，所有人工评价保持空白。'],
[58,'来源：semantic-dpo-20260928-v2完整输出、评分与轨迹审计；replay-pilot-20260927冻结对照。'],
[59,summary.splits.dev200.preference_contrast.COMET_and_BLEU_points_not_lower?'DPO开发集COMET和BLEU点值均不低于同数据SFT，仍需结合区间与具体语义。':'DPO开发集未同时提高COMET和BLEU，不能据此认定偏好训练优于同数据SFT。'],
[60,'训练对margin上升不等于未见文本质量更好。仅一个起点、一个数据顺序、27对小试，不能宣称稳定胜过DeepSeek。'],
[61,'DPO方法：https://arxiv.org/abs/2305.18290'],[62,'训练目标采用标准DPO，beta0.1；本地LoRA/Adam/batch1是本实验适配，不是论文完整复现。']];
for(const[r,t]of notes){ss.getRange(`A${r}:H${r}`).merge();ss.getRange('A'+r).values=[[t]];ss.getRange(`A${r}:H${r}`).format.rowHeight=40;}
const tr=sheets[1];title(tr,'语义偏好训练轨迹','两组各54步；SFT与DPO训练目标含义不同，分别画图，验证loss使用同一原生精度。');tr.getRange('A1:O1').merge();tr.getRange('A2:O2').merge();
tr.getRange('A4:O4').values=[['更新步','正例token','SFT loss','DPO loss','SFT梯度范数','DPO梯度范数','SFT耗时秒','DPO耗时秒','SFT峰值GB','DPO峰值GB','SFT 9步均值','DPO 9步均值','SFT损失分子','DPO偏好margin','SFT偏好margin']];tr.getRange('A4:O4').format=header;
const logs={},valid={},fits={};for(const a of ['sft','dpo']){const run=path.join(root,config.arms[a].run);logs[a]=(await fs.readFile(path.join(run,'logs/train_steps.jsonl'),'utf8')).trim().split('\n').map(JSON.parse);valid[a]=await Promise.all([0,27,54].map(async n=>(await read(path.join(run,`outputs/valid_step_${String(n).padStart(4,'0')}.json`))).loss));fits[a]=new Map((await read(path.join(run,'outputs/training-pair-fit.json'))).rows.map(x=>[x.segment_id,x]));}
tr.getRange('A5:J58').values=logs.sft.map((a,i)=>{const b=logs.dpo[i];if(a.step!==b.step||a.chosen_tokens!==b.chosen_tokens||a.segment_id!==b.segment_id)throw Error('Trajectory mismatch');return[a.step,a.chosen_tokens,a.loss,b.loss,a.gradient_norm_before_clip,b.gradient_norm_before_clip,a.seconds,b.seconds,a.peak_metal_gb,b.peak_metal_gb];});tr.getRange('A5:O58').format={...body,rowHeight:23};tr.getRange('A:O').format.columnWidth=16;tr.getRange('C5:O58').setNumberFormat('0.0000');
tr.getRange('N5:O58').values=logs.dpo.map((r,i)=>[r.preference_margin,logs.sft[i].preference_margin]);
tr.getRange('M5:M58').formulas=Array.from({length:54},(_,i)=>{const r=i+5;return[`=B${r}*C${r}`];});tr.getRange('K5:L58').formulas=Array.from({length:54},(_,i)=>{const r=i+5,s=Math.max(5,r-8);return[`=SUM(M${s}:M${r})/SUM(B${s}:B${r})`,`=AVERAGE(D${s}:D${r})`];});
tr.getRange('P4:R4').values=[['验证节点','SFT验证loss','DPO验证loss']];tr.getRange('P4:R4').format=header;tr.getRange('P5:R7').values=[0,27,54].map((n,i)=>[String(n)+'步',valid.sft[i],valid.dpo[i]]);tr.getRange('P:R').format.columnWidth=19;tr.getRange('Q5:R7').setNumberFormat('0.00000');tr.freezePanes.freezeRows(4);tr.getRange('P9:Z9').merge();tr.getRange('P9').values=[['验证节点0/27/54；最终端点固定54，不能用两种训练loss的绝对值比较翻译质量。']];
for(const[cols,label,start,end,fmt]of [[['A4:A58','K4:K58'],'SFT正例交叉熵：9步token加权均值','P11','Z27','0.00'],[['A4:A58','L4:L58'],'DPO成对目标：9步均值','P30','Z46','0.000'],[['P4:P7','Q4:Q7','R4:R7'],'原生精度开发200条验证loss','P49','Z65','0.000'],[['A4:A58','E4:E58','F4:F58'],'裁剪前梯度范数','P68','Z84','0.0'],[['A4:A58','I4:I58','J4:J58'],'累计Metal内存峰值 GB','P87','Z103','0.0'],[['A4:A58','O4:O58','N4:N58'],'更新前训练对偏好margin','P106','Z122','0.00']]){
 const chart=tr.charts.add('line',cols.map(x=>tr.getRange(x)));chart.title=label;chart.titleTextStyle.typeface=font;chart.titleTextStyle.fontSize=13;chart.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};chart.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};chart.yAxis={numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};chart.series.items.forEach((s,i)=>s.fill=(i===1||label.startsWith('DPO'))?'#B4872A':'#2D5278');chart.setPosition(start,end);
}
for(const[si,split,n,table]of [[2,'dev200',200,'SemanticDPODevReview'],[3,'regression300',300,'SemanticDPORegressionReview']]){
 const sh=sheets[si],rows=await read(path.join(report,split+'.comparison.json'));if(rows.length!==n)throw Error('Population count');
 title(sh,split==='dev200'?'语义偏好开发集逐条对照':'语义偏好暴露回归逐条对照','L列填写偏好，M列自由评价；完整译文保留，结构提示仅供核对。');sh.getRange('A1:K1').merge();sh.getRange('A2:K2').merge();
 sh.getRange('A4:V4').values=[['序号','英文原文','项目参考','GRPO起点','较强SFT','旧随机回放','27条正例SFT','旧复杂回放','27对DPO','DeepSeek第1轮','结构待审系统','偏好','我的评价','较强SFT COMET','旧随机 COMET','正例SFT COMET','旧复杂 COMET','DPO COMET','DeepSeek第1轮 COMET','条目ID','分组ID','文本模块']];sh.getRange('A4:V4').format=header;
 const order=['G_parent','SFT_S','old_random_replay','sft','old_targeted_replay','dpo','DS_01'];
 const matrix=rows.map((r,i)=>[i+1,r.source,r.reference,...order.map(k=>r.translations[k]),Object.entries(r.checks).filter(([k,f])=>order.includes(k)&&f.syntax_review_flags.length).map(([k])=>k).join(', '),null,null,...order.slice(1).map(k=>r.COMET[k]),r.segment_id,r.group_id,r.module]);sh.getRange(`A5:V${n+4}`).values=matrix.map(r=>r.map(literal));sh.getRange(`A5:V${n+4}`).format={...body,rowHeight:140};
 sh.getRange('A:A').format.columnWidth=7;sh.getRange('B:J').format.columnWidth=44;sh.getRange('K:K').format.columnWidth=25;sh.getRange('L:L').format.columnWidth=22;sh.getRange('M:M').format.columnWidth=44;sh.getRange('N:S').format.columnWidth=18;sh.getRange('T:V').format.columnWidth=29;sh.getRange(`N5:S${n+4}`).setNumberFormat('0.00000');sh.getRange(`L5:M${n+4}`).format.fill='#FFF2CC';sh.getRange(`L5:L${n+4}`).dataValidation={rule:{type:'list',values:['GRPO起点','较强SFT','旧随机回放','27条正例SFT','旧复杂回放','27对DPO','DeepSeek','并列','均需修改']}};sh.tables.add(`A4:V${n+4}`,true,table);sh.freezePanes.freezeRows(4);
 // The archived parent has one very long failed repetition. Widen its column
 // so the entire preserved failure fits within Excel's row-height limit.
 if(split==='regression300')sh.getRange('D:D').format.columnWidth=68;
 matrix.forEach((r,i)=>{const m=Math.max(...r.slice(1,10).map(t=>String(t).split('\n').reduce((n,s)=>n+Math.max(1,Math.ceil([...s].reduce((a,c)=>a+(c.codePointAt(0)>255?14:7),0)/320)),0)));sh.getRange(`A${i+5}:V${i+5}`).format.rowHeight=Math.min(405,Math.max(140,m*16+24));});
}
const pr=sheets[4],pairs=await read(path.join(root,config.arms.sft.package,'preference-pairs.json'));
title(pr,'语义偏好训练对','原译与历史负例均未改写；助手理由供复核，H/I留给人工。训练拟合不能作为泛化分数。');pr.getRange('A1:Q1').merge();pr.getRange('A2:Q2').merge();
pr.getRange('A4:Q4').values=[['序号','原文','项目原译（chosen）','历史译文（rejected）','助手筛选理由','错误类别','检索用MetricX原分','人工判定','我的评价','条目ID','本地化键','历史组号','候选索引（0起）','SFT原译logp变化','SFT负例logp变化','DPO原译logp变化','DPO负例logp变化']];pr.getRange('A4:Q4').format=header;
pr.getRange('A5:Q31').values=pairs.map((p,i)=>[i+1,p.source,p.project_target,p.rejected_candidate,p.review_reason,p.error_category,p.cached_metricx_raw,null,null,p.segment_id,p.key,p.rollout_step,p.candidate_index,fits.sft.get(p.segment_id).chosen_change,fits.sft.get(p.segment_id).rejected_change,fits.dpo.get(p.segment_id).chosen_change,fits.dpo.get(p.segment_id).rejected_change].map(literal));
pr.getRange('A5:Q31').format={...body,rowHeight:260};pr.getRange('A:A').format.columnWidth=7;pr.getRange('B:E').format.columnWidth=48;pr.getRange('F:G').format.columnWidth=23;pr.getRange('H:H').format.columnWidth=23;pr.getRange('I:I').format.columnWidth=44;pr.getRange('J:M').format.columnWidth=28;pr.getRange('N:Q').format.columnWidth=22;pr.getRange('N5:Q31').setNumberFormat('0.00000');pr.getRange('G5:G31').setNumberFormat('0.000');pr.getRange('H5:I31').format.fill='#FFF2CC';pr.getRange('H5:H31').dataValidation={rule:{type:'list',values:['同意该偏好','不认可原译','不是明确错译','需上下文','其他']}};pr.tables.add('A4:Q31',true,'SemanticDPOTrainingPairs');pr.freezePanes.freezeRows(4);
await fs.writeFile(path.join(dir,'workbook-inspection.ndjson'),(await wb.inspect({kind:'table',range:names[0]+'!A4:H26',include:'values,formulas',tableMaxRows:23,tableMaxCols:8,maxChars:5500})).ndjson);
await fs.writeFile(path.join(dir,'workbook-formula-scan.ndjson'),(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}})).ndjson);
for(const[sh,range,file]of [[names[0],'A1:H14','dev-results.png'],[names[0],'A17:H31','reg-results.png'],[names[0],'A33:F49','intervals.png'],[names[0],'A52:H62','caveats.png'],[names[1],'A1:O8','training-table.png'],[names[1],'P11:Z27','sft-loss.png'],[names[1],'P30:Z46','dpo-loss.png'],[names[1],'P49:Z65','valid-loss.png'],[names[1],'P68:Z84','gradient.png'],[names[1],'P87:Z103','memory.png'],[names[1],'P106:Z122','margin.png'],[names[2],'B4:F6','dev.png'],[names[3],'F4:J6','regression.png'],[names[3],'L4:V6','notes.png'],[names[4],'B4:E6','training-pairs.png'],[names[4],'H4:Q6','training-pair-notes.png']])await render(sh,range,file);
await(await SpreadsheetFile.exportXlsx(wb)).save(staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User edited original workbook during staging');await preserveViews();
const r={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,sheets:before.sheets.length+5,charts:before.charts+6,appended_new_model_translations:1000,training_pairs:27,new_manual_cells:1054,old_sheets_untouched:true};await write(receipt,r);console.log(JSON.stringify(r));
