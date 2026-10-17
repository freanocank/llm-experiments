import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const folder=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const target=path.join(folder,'实验记录与译文评价.xlsx');
const stage=path.join(folder,'.metricx-f-staging.xlsx');
const receiptPath=path.join(folder,'metricx-f-update-receipt.json');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=async(p,o)=>fs.writeFile(p,JSON.stringify(o,null,2)+'\n');
if(process.argv.includes('--commit')){
  const receipt=await read(receiptPath),check=await read(path.join(folder,'metricx-f-preservation-check.json'));
  if(receipt.status!=='STAGED'||hash(await fs.readFile(target))!==receipt.prior_sha256||
    hash(await fs.readFile(stage))!==receipt.staged_sha256||check.errors.length||
    check.old_sha256!==receipt.prior_sha256||check.new_sha256!==receipt.staged_sha256)
    throw new Error('Workbook or verification changed; retaining reviewer file');
  await fs.mkdir(path.join(folder,'.backups'),{recursive:true});
  receipt.backup=path.join(folder,'.backups',`metricx-f-${new Date().toISOString().replaceAll(':','-')}.xlsx.bak`);
  await fs.copyFile(target,receipt.backup,1);await fs.rename(stage,target);
  receipt.status='COMMITTED';receipt.committed_utc=new Date().toISOString();
  receipt.current_sha256=hash(await fs.readFile(target));await write(receiptPath,receipt);
  console.log(JSON.stringify({status:receipt.status,sha256:receipt.current_sha256,backup:receipt.backup}));
  process.exit(0);
}

const dirs=[250,500,750].map(n=>path.join(root,`reports/metricx-checkpoint-preview-20260923-f${n}`));
dirs.push(path.join(root,'reports/metricx-grpo-f-20260923'));
const receipts=[];
for(let i=0;i<dirs.length;i++){
  const name=i===3?'analysis-manifest.json':'manifest.json',m=await read(path.join(dirs[i],name));
  for(const x of m.files)if(hash(await fs.readFile(path.join(dirs[i],x.path)))!==x.sha256)
    throw new Error('F source artifact changed: '+x.path);
  receipts.push({report:path.relative(root,dirs[i]),manifest_sha256:hash(await fs.readFile(path.join(dirs[i],name)))});
}
const previews=await Promise.all(dirs.slice(0,3).map(async dir=>({
  summary:await read(path.join(dir,'summary.json')),
  validation:await read(path.join(dir,'validation_snapshot.local.json')),
  rows:await read(path.join(dir,'comparison.local.json'))
})));
const formal=await read(path.join(dirs[3],'summary.json'));
const selected=await read(path.join(dirs[3],'comparison.local.json'));
const logs=(await read(path.join(dirs[3],'training_steps.json'))).F;
const result=formal.results.F;
if(formal.records!==200||formal.groups!==21||result.groups!==1003||result.rollouts!==4012||
  result.selected_step!==1003||logs.length!==1003||logs.some((r,i)=>r.step!==i+1)||
  previews.some((p,i)=>p.summary.records!==200||p.validation.step!==[250,500,750][i]||p.rows.length!==200)||
  selected.length!==200||new Set(selected.map(r=>r.segment_id)).size!==200)
  throw new Error('Incomplete formal F training or 200-row checkpoints');
const byId=previews.map(p=>new Map(p.rows.map(r=>[r.segment_id,r])));
byId.push(new Map(selected.map(r=>[r.segment_id,r])));
if(byId.some(m=>m.size!==200))throw new Error('Duplicate checkpoint IDs');

const oldHash=hash(await fs.readFile(target));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(target));
const review=wb.worksheets.getItem('逐条对照'),oldNames=wb.worksheets.items.map(s=>s.name);
if(oldNames.length!==19||wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)!==53||
  oldNames.includes('GRPO F矩阵')||oldNames.includes('GRPO F训练明细'))
  throw new Error('Workbook version differs from verified low-rate append');
const oldReview=JSON.stringify({values:review.getRange('A4:AB204').values,
  formulas:review.getRange('A4:AB204').formulas});
const rows=review.getRange('A4:AB204').values;
if(rows[0][9]!=='我的评价'||rows[0][10]!=='条目ID'||
  review.getRange('AC4:AF204').values.flat().some(v=>v!==null&&v!==''))
  throw new Error('Review layout or new append columns occupied');
for(const row of rows.slice(1)){
  for(const map of byId){const r=map.get(row[10]);
    if(!r||r.source!==row[1]||r.reference!==row[2])throw new Error('ID/source/reference mismatch '+row[10]);}
}
const fingerprint=name=>{const s=wb.worksheets.getItem(name);return hash(Buffer.from(JSON.stringify({
  values:s.getUsedRange(true).values,formulas:s.getUsedRange(true).formulas,
  charts:s.charts.items.map(c=>[c.type,c.title.text,c.series.items.map(x=>[x.formula,x.categoryFormula])])
})));};
const frozen=new Map(oldNames.filter(n=>n!=='逐条对照').map(n=>[n,fingerprint(n)]));
for(const part of execFileSync('/usr/bin/unzip',['-Z1',target],{encoding:'utf8'}).split('\n').filter(p=>/^xl\/tables\/.*\.xml$/.test(p))){
  const xml=execFileSync('/usr/bin/unzip',['-p',target,part],{encoding:'utf8'});
  if(xml.includes('name="TranslationReview"')&&/<(?:\w+:)?filterColumn/.test(xml))
    throw new Error('Active reviewer table filter needs preservation');
}
const font='Helvetica Neue';
const header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},
  wrapText:true,verticalAlignment:'center',rowHeight:44};
const body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
review.getRange('AC4:AF204').copyFrom(review.getRange('X4:AA204'),'all');
review.getRange('AC4:AF4').values=[['F：GRPO第250组（中途）','F：GRPO第500组（中途）',
  'F：GRPO第750组（中途）','F：GRPO最终所选（1003组）']];
review.getRange('AC4:AF4').format=header;
review.getRange('AC5:AF204').values=rows.slice(1).map(row=>[
  ...byId.slice(0,3).map(map=>map.get(row[10]).candidate),byId[3].get(row[10]).F]);
review.getRange('AC5:AF204').format=body;review.getRange('AC:AF').format.columnWidth=38;
const table=review.tables.items.find(t=>t.name==='TranslationReview');
if(!table)throw new Error('Review table absent');
const settings={style:table.style,showHeaders:table.showHeaders,showTotals:table.showTotals,
  showBandedColumns:table.showBandedColumns,showFilterButton:table.showFilterButton};
table.delete();const newTable=review.tables.add('A4:AF204',true,'TranslationReview');
for(const [k,v]of Object.entries(settings))if(v!==undefined)newTable[k]=v;
review.getRange('A2').values=[['同一200条开发验证文本；J列可填写评价。AC／AD／AE列是F的中途节点，AF列为F最终所选1003组。']];
for(let n=5;n<=204;n++){
  const range=review.getRange(`AC${n}:AF${n}`);
  const count=range.values[0].map(t=>String(t??'').split('\n').reduce((a,line)=>a+
    Math.max(1,Math.ceil([...line].reduce((sum,ch)=>sum+(ch.codePointAt(0)>255?14:7),0)/266)),0));
  range.format.rowHeight=Math.max(range.format.rowHeight??0,Math.min(405,Math.max(...count)*16+24));
}

const matrix=wb.worksheets.add('GRPO F矩阵');matrix.showGridLines=false;
matrix.getRange('A1:N160').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};
matrix.getRange('A:N').format.columnWidth=15;matrix.getRange('A:A').format.columnWidth=28;
matrix.getRange('A1').values=[['GRPO F 完整训练与选点']];matrix.getRange('A1').format.font={name:font,size:17,bold:true};
matrix.getRange('A2').values=[['从冻结基座训练1003组。按四个预定节点的最低MetricX选第1003组；COMET／BLEU只作独立验证。']];
matrix.getRange('A4:I4').values=[['系统','组数','累计更新','COMET','BLEU','chrF','MetricX ↓','译文条数','选点状态']];
matrix.getRange('A4:I4').format=header;
const a=formal.aggregate_metrics;
const stageRows=[['原版基座A',null,null,a.COMET.A,a.BLEU.A,a.chrF.A,null,200,'未微调'],
  ['原B SFT',null,null,a.COMET.B,a.BLEU.B,a.chrF.B,null,200,'原始SFT'],
  ...previews.map((p,i)=>{const step=[250,500,750][i];return [
    `F 第${step}组`,step,logs[step-1].optimizer_updates,
    p.summary.metrics.COMET.candidate,p.summary.metrics.BLEU.candidate,
    p.summary.metrics.chrF.candidate,p.validation.mean_MetricX,200,'未选检查点'];}),
  ['F 第1003组',1003,result.optimizer_updates,a.COMET.F,a.BLEU.F,a.chrF.F,
    result.selected_valid_MetricX,200,'最终所选'],
  ['DeepSeek Flash',null,null,a.COMET.E,a.BLEU.E,a.chrF.E,null,200,'固定API对照']];
matrix.getRange('A5:I11').values=stageRows;matrix.getRange('A5:I11').format={...body,rowHeight:36};
matrix.getRange('D5:D11').setNumberFormat('0.00000');
matrix.getRange('E5:G11').setNumberFormat('0.000');matrix.getRange('I:I').format.columnWidth=20;
matrix.getRange('A13:J13').values=[['对照（F节点−DeepSeek）','COMET差','95%下界','95%上界',
  'BLEU差','95%下界','95%上界','chrF差','95%下界','95%上界']];matrix.getRange('A13:J13').format=header;
for(let i=0;i<4;i++){
  const source=i<3?previews[i].summary.contrasts.deepseek:formal.contrasts.F_minus_E;
  const row=14+i,checkpoint=[250,500,750,1003][i];
  const c=i<3?source:{...source};
  matrix.getRange(`A${row}:J${row}`).values=[[`F${checkpoint} − DeepSeek`,null,
    ...c.COMET.paired_group_bootstrap_95_percent,null,...c.BLEU.paired_group_bootstrap_95_percent,
    null,...c.chrF.paired_group_bootstrap_95_percent]];
  for(const [dst,metric]of [['B','D'],['E','E'],['H','F']])
    matrix.getRange(`${dst}${row}`).formulas=[[`=${metric}${7+i}-${metric}11`]];
}
matrix.getRange('B14:D17').setNumberFormat('0.00000');
matrix.getRange('E14:J17').setNumberFormat('0.000');
matrix.getRange('A19').values=[['21隔离组、2000次配对重采样、seed42；描述区间未经多重比较校正。训练MetricX越低越好，译文指标越高越好。']];
matrix.getRange('A20').values=[['最终test/challenge未使用，结构风险标记仍待人工判断。']];
matrix.getRange('A21').values=[['逐组曲线按50组汇总；最后一个窗口仅3组，末点波动不可与完整50组窗口等量解读。']];

const detail=wb.worksheets.add('GRPO F训练明细');detail.showGridLines=false;
detail.getRange('A1:Y1007').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};
detail.getRange('A:Y').format.columnWidth=15;detail.getRange('C:C').format.columnWidth=33;
detail.getRange('A1').values=[['GRPO F 完整1003组训练记录']];detail.getRange('A1').format.font={name:font,size:17,bold:true};
detail.getRange('A2').values=[['零方差组不更新；原日志里未计算的梯度／概率字段记0，不代表测得0。策略loss不等于翻译质量。']];
detail.getRange('A4:Y4').values=wb.worksheets.getItem('GRPO训练明细').getRange('A4:Y4').values;
detail.getRange('A4:Y4').format=header;
const fields=['step','segment_id','optimizer_updates','zero_variance_groups','mean_reward',
  'reward_std','loss','gradient_norm_before_clip','learning_rate','sampling_seconds',
  'reward_seconds','seconds','completion_tokens','caps','empty','max_logp_difference',
  'max_candidate_mean_logp_difference','peak_metal_gb','active_metal_gb',
  'mean_metricx_raw','mean_bleu','mean_diversity','mean_length'];
detail.getRange('A5:Y1007').values=logs.map((r,i)=>['F',...fields.map(k=>r[k]),
  r.optimizer_updates>(i?logs[i-1].optimizer_updates:0)?'是':'否']);
detail.getRange('A5:Y1007').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};
detail.getRange('F5:I1007').setNumberFormat('0.00000');
detail.getRange('J5:J1007').setNumberFormat('0.00E+00');
detail.getRange('K5:M1007').setNumberFormat('0.000');
detail.getRange('Q5:R1007').setNumberFormat('0.000000');
detail.getRange('S5:X1007').setNumberFormat('0.0000');
detail.tables.add('A4:Y1007',true,'MetricXFTrainingSteps');detail.freezePanes.freezeRows(4);

matrix.getRange('P110:R110').values=[['节点','F COMET','DeepSeek COMET']];
matrix.getRange('T110:V110').values=[['节点','F BLEU','DeepSeek BLEU']];
matrix.getRange('X110:Y110').values=[['节点','F MetricX']];
for(let i=0;i<4;i++){
  const row=111+i,source=7+i,step=[250,500,750,1003][i];
  matrix.getRange(`P${row}`).values=[[String(step)]];
  matrix.getRange(`Q${row}:R${row}`).formulas=[[`=D${source}`,'=$D$11']];
  matrix.getRange(`T${row}`).values=[[String(step)]];
  matrix.getRange(`U${row}:V${row}`).formulas=[[`=E${source}`,'=$E$11']];
  matrix.getRange(`X${row}`).values=[[String(step)]];
  matrix.getRange(`Y${row}`).formulas=[[`=G${source}`]];
}
matrix.getRange('P130:T130').values=[['结束组数','训练奖励50组均值','梯度范数更新组均值','秒／组50组均值','Metal峰值GB']];
for(let w=0;w<21;w++){
  const row=131+w,start=5+w*50,end=Math.min(1007,start+49),src="'GRPO F训练明细'!";
  matrix.getRange(`P${row}`).values=[[String(Math.min(1003,(w+1)*50))]];
  matrix.getRange(`Q${row}:T${row}`).formulas=[[
    `=AVERAGE(${src}F${start}:F${end})`,
    `=AVERAGEIF(${src}I${start}:I${end},">0")`,
    `=AVERAGE(${src}M${start}:M${end})`,
    `=MAX(${src}S${start}:S${end})`]];
}
function chart(type,source,title,left,right,format,legend=false){
  const c=matrix.charts.add(type,source);c.title=title;c.setPosition(left,right);
  c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.hasLegend=legend;
  if(legend)c.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};
  c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};
  c.yAxis={numberFormatCode:format,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};
  return c;
}
chart('line',matrix.getRange('P110:R114'),'COMET（200条完整验证）','A22','G38','0.000',true);
chart('line',matrix.getRange('T110:V114'),'BLEU（200条完整验证）','H22','N38','0.0',true);
chart('line',matrix.getRange('X110:Y114'),'MetricX（越低越好）','A41','G57','0.000');
for(const [col,title,left,right,format]of [
  ['Q','训练奖励（50组均值）','H41','N57','0.00'],
  ['R','裁剪前梯度范数（更新组）','A60','G76','0.0'],
  ['S','训练耗时（秒／组）','H60','N76','0.00'],
  ['T','Metal进程峰值（GB）','A79','G95','0.00']]){
  const c=chart('line',[matrix.getRange('P130:P151'),matrix.getRange(`${col}130:${col}151`)],
    title,left,right,format);c.xAxis={tickLabelInterval:3};
}

if(JSON.stringify({values:review.getRange('A4:AB204').values,
  formulas:review.getRange('A4:AB204').formulas})!==oldReview)
  throw new Error('Prior translations or J reviewer column changed');
for(const [name,digest]of frozen)if(fingerprint(name)!==digest)
  throw new Error('Unrelated worksheet changed: '+name);
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',
  options:{useRegex:true,maxResults:40},summary:'MetricX F formula scan'});
await fs.writeFile(path.join(folder,'metricx-f-formula-scan.ndjson'),scan.ndjson);
async function render(sheetName,range,name){const blob=await wb.render({sheetName,range,scale:1,format:'png'});
  await fs.writeFile(path.join(folder,name),new Uint8Array(await blob.arrayBuffer()));}
for(const [sheet,range,name]of [['逐条对照','AB4:AF7','review'],
  ['GRPO F矩阵','A1:J20','matrix'],['GRPO F矩阵','A22:N38','chart-scores'],
  ['GRPO F矩阵','A41:N57','chart-reward'],['GRPO F矩阵','A60:N76','chart-training'],
  ['GRPO F矩阵','A79:G95','chart-memory'],['GRPO F训练明细','A1:Y7','detail']])
  await render(sheet,range,`metricx-f-${name}.png`);
await(await SpreadsheetFile.exportXlsx(wb)).save(stage);
if(hash(await fs.readFile(target))!==oldHash)throw new Error('Reviewer workbook changed while staging');
await write(receiptPath,{status:'STAGED',utc:new Date().toISOString(),prior_sha256:oldHash,
  staged_sha256:hash(await fs.readFile(stage)),sources:receipts,added_translations:800,
  grpo_groups:1003,selected_step:1003,sheets:wb.worksheets.items.map(s=>s.name),
  chart_count:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),
  builder_sha256:hash(await fs.readFile(fileURLToPath(import.meta.url)))});
console.log(JSON.stringify({status:'STAGED',added_translations:800,sheets:wb.worksheets.items.length,
  charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)}));
