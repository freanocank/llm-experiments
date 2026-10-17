import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {SpreadsheetFile, FileBlob} from '@oai/artifact-tool';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const folder=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const target=path.join(folder,'实验记录与译文评价.xlsx');
const staging=path.join(folder,'.metricx-preview-staging.xlsx');
const receiptPath=path.join(folder,'metricx-preview-update-receipt.json');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=async(p,o)=>fs.writeFile(p,JSON.stringify(o,null,2)+'\n');

if(process.argv.includes('--commit')){
  const r=await read(receiptPath);
  if(r.status!=='STAGED'||digest(await fs.readFile(target))!==r.prior_sha256||digest(await fs.readFile(staging))!==r.staged_sha256)throw new Error('Workbook changed; preserve current annotations and rebuild');
  await fs.mkdir(path.join(folder,'.backups'),{recursive:true});
  r.backup=path.join(folder,'.backups',`metricx-preview-${new Date().toISOString().replaceAll(':','-')}.xlsx.bak`);
  await fs.copyFile(target,r.backup,1);
  await fs.rename(staging,target);
  r.status='COMMITTED';r.committed_utc=new Date().toISOString();r.current_sha256=r.staged_sha256;
  await write(receiptPath,r);console.log(JSON.stringify(r));process.exit(0);
}

const oldBytes=await fs.readFile(target),oldHash=digest(oldBytes);
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(target));
async function render(sheetName,range,file){
  const b=await wb.render({sheetName,range,scale:1,format:'png'});
  await fs.writeFile(path.join(folder,file),new Uint8Array(await b.arrayBuffer()));
}
if(process.argv.includes('--inspect')){
  console.log((await wb.inspect({kind:'sheet',include:'id,name',maxChars:3000})).ndjson);
  console.log((await wb.inspect({kind:'table',range:'逐条对照!J4:Q5',include:'values,formulas',tableMaxRows:2,tableMaxCols:8,maxChars:2000})).ndjson);
  await render('逐条对照','O4:Q7','metricx-before-review.png');
  await render('SFT参数矩阵','A1:I9','metricx-before-matrix.png');
  console.log(JSON.stringify({prior_sha256:oldHash}));process.exit(0);
}

if(wb.worksheets.items.some(s=>s.name.startsWith('GRPO')))throw new Error('Existing GRPO sheets require a new deliberate update');
const packs=[];
for(const step of [250,500]){
  const dir=path.join(root,`reports/metricx-checkpoint-preview-20260923-c${step}`);
  const manifest=await read(path.join(dir,'manifest.json'));
  for(const f of manifest.files)if(digest(await fs.readFile(path.join(dir,f.path)))!==f.sha256)throw new Error('Score artifact changed: '+f.path);
  const summary=await read(path.join(dir,'summary.json'));
  const rows=await read(path.join(dir,'comparison.local.json'));
  const validation=await read(path.join(dir,'validation_snapshot.local.json'));
  if(summary.records!==200||rows.length!==200||summary.step!==step||validation.caps!==0)throw new Error('Incomplete validation');
  packs.push({step,dir,summary,rows,validation,summaryHash:digest(await fs.readFile(path.join(dir,'summary.json'))),byId:new Map(rows.map(r=>[r.segment_id,r]))});
}
const rawTrain=(await fs.readFile(path.join(root,'runs/2026-09-22_metricx_grpo_c_01/logs/train_steps.jsonl'),'utf8')).split('\n').slice(0,500);
const logs=rawTrain.map(JSON.parse);
if(logs.length!==500||logs.some((r,i)=>r.step!==i+1))throw new Error('Incomplete first 500 training groups');
const trainSnapshot=path.join(folder,'metricx-preview-training-0500.jsonl');
await fs.writeFile(trainSnapshot,rawTrain.join('\n')+'\n');
const review=wb.worksheets.getItem('逐条对照');
const oldValues=review.getRange('A4:Q204').values,oldFormulas=review.getRange('A4:Q204').formulas;
if(oldValues[0][9]!=='我的评价'||oldValues[0][10]!=='条目ID')throw new Error('Review schema differs');
if(review.getRange('R4:S204').values.flat().some(v=>v!==null&&v!==''))throw new Error('Append columns occupied');
if(packs.some(p=>p.byId.size!==200||oldValues.slice(1).some(r=>!p.byId.has(r[10]))))throw new Error('Review IDs differ');
const frozenSheets=wb.worksheets.items.filter(s=>s.name!=='逐条对照').map(s=>s.name);
const fingerprint=name=>{const s=wb.worksheets.getItem(name);return JSON.stringify({values:s.getUsedRange(true).values,formulas:s.getUsedRange(true).formulas,charts:s.charts.items.map(c=>[c.type,c.title.text,c.series.items.map(x=>[x.formula,x.categoryFormula])])});};
const snapshots=new Map(frozenSheets.map(n=>[n,fingerprint(n)]));
const tableParts=execFileSync('/usr/bin/unzip',['-Z1',target],{encoding:'utf8'}).split('\n').filter(p=>/^xl\/tables\/.*\.xml$/.test(p));
for(const p of tableParts){const xml=execFileSync('/usr/bin/unzip',['-p',target,p],{encoding:'utf8'});if(xml.includes('name="TranslationReview"')&&xml.includes('<filterColumn'))throw new Error('Active filter needs preservation before resizing');}
const font='Helvetica Neue';
const body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
const header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:44};
review.getRange('R4:S4').values=[['C：GRPO第250组（中途）','C：GRPO第500组（中途）']];
review.getRange('R4:S4').format=header;
review.getRange('R5:S204').values=oldValues.slice(1).map(r=>packs.map(p=>p.byId.get(r[10]).candidate));
review.getRange('R5:S204').format=body;review.getRange('R:S').format.columnWidth=38;
const table=review.tables.items.find(t=>t.name==='TranslationReview');
if(!table)throw new Error('Review table missing');
const tableStyle=table.style;table.delete();
review.tables.add('A4:S204',true,'TranslationReview').style=tableStyle;
review.getRange('A2').values=[['同一200条验证文本；J列可填写评价。R／S列为C组第250／500组中途译文，尚未选定最终checkpoint。']];
for(let row=5;row<=204;row++){
  const r=review.getRange(`R${row}:S${row}`);
  const lines=r.values[0].map(t=>String(t??'').split('\n').reduce((n,line)=>n+Math.max(1,Math.ceil([...line].reduce((sum,c)=>sum+(c.codePointAt(0)>255?14:7),0)/(38*7))),0));
  r.format.rowHeight=Math.max(r.format.rowHeight??0,Math.min(405,Math.max(...lines)*16+24));
}
function sheet(name,range){const s=wb.worksheets.add(name);s.showGridLines=false;s.getRange(range).format={font:{name:font,size:11,color:'#293647'},rowHeight:25};s.getRange('A:N').format.columnWidth=13;return s;}
const matrix=sheet('GRPO检查点','A1:N100'),detail=sheet('GRPO训练明细','A1:Y504');
matrix.getRange('A1').values=[['GRPO C 组中途验证']];matrix.getRange('A1').format.font={name:font,size:17,bold:true};
matrix.getRange('A2').values=[['同一200条开发验证文本，21个分组。完整训练尚未结束；300条test与100条challenge未使用。']];
matrix.getRange('A4:I4').values=[['系统','GRPO组数','实际更新','COMET','BLEU','chrF','MetricX ↓','验证条数','阶段']];matrix.getRange('A4:I4').format=header;
const s=packs[0].summary;
const modelRows=[['A 原版',0,0,s.metrics.COMET.base,s.metrics.BLEU.base,s.metrics.chrF.base,null,200,'原版对照'],['B 原SFT',0,0,s.metrics.COMET.sft,s.metrics.BLEU.sft,s.metrics.chrF.sft,null,200,'C组初始化'],...packs.map(p=>['C 第'+p.step+'组',p.step,logs[p.step-1].optimizer_updates,p.summary.metrics.COMET.candidate,p.summary.metrics.BLEU.candidate,p.summary.metrics.chrF.candidate,p.validation.mean_MetricX,200,'中途预览']),['E DeepSeek Flash',0,0,s.metrics.COMET.deepseek,s.metrics.BLEU.deepseek,s.metrics.chrF.deepseek,null,200,'固定API对照']];
matrix.getRange('A5:I9').values=modelRows;matrix.getRange('A5:I9').format={...body,rowHeight:38};matrix.getRange('A:A').format.columnWidth=26;matrix.getRange('I:I').format.columnWidth=23;
matrix.getRange('D5:D9').setNumberFormat('0.00000');matrix.getRange('E5:G9').setNumberFormat('0.000');
matrix.getRange('A11').values=[['四个预定checkpoint全部完成后，按验证MetricX最低值选择。COMET／BLEU用于另行比较；未评分的MetricX留空。']];
matrix.getRange('A12').values=[['训练质量奖励为1−MetricX/25。MetricX降低时，COMET和BLEU可能不升；本表不改变原选择规则。']];
matrix.getRange('A14:J14').values=[['对照（左−右）','COMET差','95%下界','95%上界','BLEU差','95%下界','95%上界','chrF差','95%下界','95%上界']];matrix.getRange('A14:J14').format=header;
let n=15;
for(const p of packs)for(const b of ['sft','deepseek']){
  const c=p.summary.contrasts[b],row=p.step===250?7:8,other=b==='sft'?6:9;
  matrix.getRange(`A${n}:J${n}`).values=[[`C${p.step} − ${b==='sft'?'B':'DeepSeek'}`,null,...c.COMET.paired_group_bootstrap_95_percent,null,...c.BLEU.paired_group_bootstrap_95_percent,null,...c.chrF.paired_group_bootstrap_95_percent]];
  for(const [dst,src]of [['B','D'],['E','E'],['H','F']])matrix.getRange(`${dst}${n}`).formulas=[[`=${src}${row}-${src}${other}`]];
  n++;
}
matrix.getRange('B15:D18').setNumberFormat('0.00000');matrix.getRange('E15:J18').setNumberFormat('0.000');
matrix.getRange('A20').values=[['95%区间来自21个分组的2000次配对重采样，seed42；单训练种子，多次查看验证集，区间未作多重比较校正。']];
matrix.getRange('A21').values=[['评分来源：metricx-checkpoint-preview-20260923-c250、c500；逐组日志保存前500组快照。']];
matrix.getRange('A22').values=[['方法：https://aclanthology.org/2026.eamt-1.17/；指标：https://github.com/google-research/metricx']];
matrix.getRange('A23').values=[['下图横轴为C组已训练源文组数；0代表原B。训练示例持续变化，采样奖励曲线不等于验证质量。']];
detail.getRange('A1').values=[['GRPO C 前500组训练记录']];detail.getRange('A2').values=[['固定到第500组；训练仍在继续。最后一列说明是否实际计算梯度。原日志的未计算项为0，不能解释成测得0。']];
detail.getRange('A3').values=[['MetricX为原始错误分数，越低越好。Metal内存仅含训练进程，不包括独立评分进程；耗时来自并发运行。']];
const fields=['step','segment_id','optimizer_updates','zero_variance_groups','mean_reward','reward_std','loss','gradient_norm_before_clip','learning_rate','sampling_seconds','reward_seconds','seconds','completion_tokens','caps','empty','max_logp_difference','max_candidate_mean_logp_difference','peak_metal_gb','active_metal_gb','mean_metricx_raw','mean_bleu','mean_diversity','mean_length'];
detail.getRange('A4:Y4').values=[['系统','源文组序号','条目ID','累计更新','累计零方差组','训练奖励均值','奖励组内标准差','策略loss','裁剪前梯度范数','学习率','采样秒数','评分秒数','每组总秒数','四候选token数','封顶候选数','空候选数','log概率最大差','候选平均差上限','Metal峰值GB','Metal活动GB','原始MetricX均值','句级BLEU均值0–1','多样性均值','长度分项均值','本组有梯度计算']];detail.getRange('A4:Y4').format=header;
detail.getRange('A5:Y504').values=logs.map((r,i)=>['C',...fields.map(k=>r[k]),r.optimizer_updates>(i?logs[i-1].optimizer_updates:0)?'是':'否']);
detail.getRange('A:Y').format.columnWidth=17;detail.getRange('C:C').format.columnWidth=33;
detail.getRange('F5:I504').setNumberFormat('0.00000');detail.getRange('H5:H504').setNumberFormat('0.00E+00');detail.getRange('J5:J504').setNumberFormat('0.00E+00');detail.getRange('K5:M504').setNumberFormat('0.000');detail.getRange('Q5:R504').setNumberFormat('0.000000');detail.getRange('S5:X504').setNumberFormat('0.0000');
detail.tables.add('A4:Y504',true,'MetricXGRPOPreviewTraining');detail.freezePanes.freezeRows(4);
function chart(source,title,position,format,legend=false){
  const c=matrix.charts.add('line',source);c.setPosition(...position);c.title=title;c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.hasLegend=legend;
  c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};c.yAxis={numberFormatCode:format,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};
  if(legend)c.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};
}
for(const [start,scoreCol,title,pos,format]of [['P','D','验证COMET（纵轴局部放大）',['A25','G42'],'0.000'],['T','E','验证BLEU（纵轴局部放大）',['H25','N42'],'0.0']]){
  const col=start==='P'?15:19;
  matrix.getRangeByIndexes(103,col,4,3).values=[['GRPO组数','C','DeepSeek'],['0',null,null],['250',null,null],['500',null,null]];
  for(let i=0;i<3;i++)matrix.getRangeByIndexes(104+i,col+1,1,2).formulas=[[`=${scoreCol}${6+i}`,`=${scoreCol}9`]];
  chart(matrix.getRangeByIndexes(103,col,4,3),title,pos,format,true);
}
const curves=[['F','mean_reward','训练奖励（50组均值）','0.00','AVERAGE'],['U','mean_metricx_raw','训练MetricX（越低越好）','0.00','AVERAGE'],['I','gradient_norm_before_clip','梯度范数（仅实际更新组）','0.0','NONZERO'],['M','seconds','训练耗时（秒／组，50组均值）','0.00','AVERAGE'],['S','peak_metal_gb','训练进程Metal峰值（GB）','0.00','MAX'],['Q','max_logp_difference','log概率最大差（50组上限）','0.00000','MAX']];
for(let m=0;m<curves.length;m++){
  const [col,key,title,format,fn]=curves[m],top=112+m*14;
  matrix.getRange(`P${top}:Q${top}`).values=[['源文组序号','C']];
  for(let w=0;w<10;w++){
    const row=top+w+1,first=5+w*50,last=first+49;
    matrix.getRange(`P${row}`).values=[[String((w+1)*50)]];
    const range=`'GRPO训练明细'!${col}${first}:${col}${last}`;
    matrix.getRange(`Q${row}`).formulas=[[fn==='NONZERO'?`=AVERAGEIF(${range},">0")`:`=${fn}(${range})`]];
    const values=logs.slice(w*50,w*50+50).map(r=>r[key]).filter(v=>fn!=='NONZERO'||v>0);
    const expected=fn==='MAX'?Math.max(...values):values.reduce((a,b)=>a+b,0)/values.length;
    const actual=matrix.getRange(`Q${row}`).values[0][0];
    if(typeof actual!=='number'||Math.abs(actual-expected)>Math.max(1e-10,Math.abs(expected)*1e-10))throw new Error('Curve formula does not reconcile');
  }
  matrix.getRange(`Q${top+1}:Q${top+10}`).setNumberFormat(format);
  const y=45+Math.floor(m/2)*20,left=m%2?'H':'A',right=m%2?'N':'G';
  chart(matrix.getRange(`P${top}:Q${top+10}`),title,[`${left}${y}`,`${right}${y+17}`],format);
}
if(JSON.stringify(oldValues)!==JSON.stringify(review.getRange('A4:Q204').values)||JSON.stringify(oldFormulas)!==JSON.stringify(review.getRange('A4:Q204').formulas))throw new Error('Old review values or annotations changed');
for(const name of frozenSheets)if(fingerprint(name)!==snapshots.get(name))throw new Error('Unrelated sheet changed: '+name);
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:40},summary:'MetricX preview formula scan'});
await fs.writeFile(path.join(folder,'metricx-preview-formula-scan.ndjson'),scan.ndjson);
console.log((await wb.inspect({kind:'table',range:'GRPO检查点!A4:I9',include:'values,formulas',tableMaxRows:6,tableMaxCols:9,maxChars:2600})).ndjson);
for(const [name,range,file]of [['逐条对照','Q4:S7','metricx-preview-review.png'],['GRPO检查点','A1:J23','metricx-preview-matrix.png'],['GRPO检查点','A25:N42','metricx-preview-validation-charts.png'],['GRPO检查点','A45:N62','metricx-preview-training-1.png'],['GRPO检查点','A65:N82','metricx-preview-training-2.png'],['GRPO检查点','A85:N102','metricx-preview-training-3.png'],['GRPO训练明细','A1:J8','metricx-preview-detail.png']])await render(name,range,file);
await(await SpreadsheetFile.exportXlsx(wb)).save(staging);
if(digest(await fs.readFile(target))!==oldHash)throw new Error('Workbook changed during staging; annotations retained on disk');
await write(receiptPath,{status:'STAGED',utc:new Date().toISOString(),prior_sha256:oldHash,staged_sha256:digest(await fs.readFile(staging)),source_reports:packs.map(p=>({report:path.relative(root,p.dir),summary_sha256:p.summaryHash})),training_snapshot_sha256:digest(await fs.readFile(trainSnapshot)),old_review_values_formulas_and_notes_unchanged:true,unrelated_sheets_unchanged:frozenSheets,added_translations:400,training_groups:500,chart_count:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),sheets:wb.worksheets.items.map(s=>s.name)});
await fs.copyFile(fileURLToPath(import.meta.url),path.join(folder,'metricx-preview-workbook-builder.mjs'));
console.log(JSON.stringify({status:'STAGED',prior_sha256:oldHash,added_translations:400,training_groups:500}));
