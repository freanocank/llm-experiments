import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const folder=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const target=path.join(folder,'实验记录与译文评价.xlsx');
const stage=path.join(folder,'.expanded-low-lr-staging.xlsx');
const receiptPath=path.join(folder,'expanded-low-lr-update-receipt.json');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=async(p,o)=>fs.writeFile(p,JSON.stringify(o,null,2)+'\n');

if(process.argv.includes('--commit')){
  const receipt=await read(receiptPath);
  const check=await read(path.join(folder,'expanded-low-lr-preservation-check.json'));
  if(receipt.status!=='STAGED'||hash(await fs.readFile(target))!==receipt.prior_sha256||
    hash(await fs.readFile(stage))!==receipt.staged_sha256||check.errors.length||
    check.old_sha256!==receipt.prior_sha256||check.new_sha256!==receipt.staged_sha256)
    throw new Error('Staging or preservation check changed; reviewer workbook retained');
  await fs.mkdir(path.join(folder,'.backups'),{recursive:true});
  receipt.backup=path.join(folder,'.backups',`expanded-low-lr-${new Date().toISOString().replaceAll(':','-')}.xlsx.bak`);
  await fs.copyFile(target,receipt.backup,1);await fs.rename(stage,target);
  receipt.status='COMMITTED';receipt.committed_utc=new Date().toISOString();
  receipt.current_sha256=hash(await fs.readFile(target));await write(receiptPath,receipt);
  console.log(JSON.stringify({status:receipt.status,sha256:receipt.current_sha256,backup:receipt.backup}));
  process.exit(0);
}

const report=path.join(root,'reports/sft-expanded-expanded_lr2p5e6-20260923');
const paired=path.join(root,'reports/sft-expanded-lr2p5e6-vs-fresh-20260923');
const sources=[];
for(const dir of [report,paired]){
  const manifestName=dir===report?'analysis-manifest.json':'manifest.json';
  const manifest=await read(path.join(dir,manifestName));
  for(const item of manifest.files)
    if(hash(await fs.readFile(path.join(dir,item.path)))!==item.sha256)
      throw new Error('Source changed: '+item.path);
  sources.push({report:path.relative(root,dir),manifest_sha256:hash(await fs.readFile(path.join(dir,manifestName)))});
}
const summary=await read(path.join(report,'summary.json'));
const pair=await read(path.join(paired,'summary.json'));
const rows=await read(path.join(report,'comparison.local.json'));
const logs=(await read(path.join(report,'training_steps.json'))).expanded_lr2p5e6;
const result=summary.results.expanded_lr2p5e6;
if(summary.records!==200||summary.groups!==21||pair.records!==200||pair.groups!==21||
  rows.length!==200||new Set(rows.map(r=>r.segment_id)).size!==200||
  logs.length!==6463||logs.some((r,i)=>r.step!==i+1)||result.selected_step!==6463||
  result.translations!==200||result.caps!==0||result.empty!==0||
  result.reload_loss_difference!==0||!result.reload_greedy_equal||!result.base_weight_unchanged)
  throw new Error('Low-learning-rate run or report is incomplete');
for(const metric of ['COMET','BLEU','chrF'])
  if(Math.abs(summary.aggregate_metrics[metric].expanded_lr2p5e6-pair.aggregate_metrics[metric].low_rate)>1e-10)
    throw new Error('Main and paired metrics differ');
const byId=new Map(rows.map(r=>[r.segment_id,r]));
const prior=hash(await fs.readFile(target));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(target));
const review=wb.worksheets.getItem('逐条对照');
const detail=wb.worksheets.getItem('扩大SFT训练明细');
const oldNames=wb.worksheets.items.map(s=>s.name);
if(oldNames.length!==18||wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)!==49||
  oldNames.includes('扩大SFT低学习率'))throw new Error('Unexpected workbook generation');
const oldReview=JSON.stringify({values:review.getRange('A4:AA204').values,formulas:review.getRange('A4:AA204').formulas});
const oldDetail=JSON.stringify({values:detail.getRange('A4:K12930').values,formulas:detail.getRange('A4:K12930').formulas});
const fingerprint=name=>{const s=wb.worksheets.getItem(name);return hash(Buffer.from(JSON.stringify({
  values:s.getUsedRange(true).values,formulas:s.getUsedRange(true).formulas,
  charts:s.charts.items.map(c=>[c.type,c.title.text,c.series.items.map(x=>[x.formula,x.categoryFormula])])
})));};
const frozen=new Map(oldNames.filter(n=>!['逐条对照','扩大SFT训练明细'].includes(n)).map(n=>[n,fingerprint(n)]));
const existing=review.getRange('A4:AA204').values;
if(existing[0][9]!=='我的评价'||existing[0][10]!=='条目ID'||
  review.getRange('AB4:AB204').values.flat().some(v=>v!==null&&v!==''))
  throw new Error('Review layout or append column occupied');
for(const row of existing.slice(1)){
  const r=byId.get(row[10]);
  if(!r||r.source!==row[1]||r.reference!==row[2]||!r.expanded_lr2p5e6)
    throw new Error('ID/source/reference mismatch '+row[10]);
}
if(detail.getRange('A12931:K12933').values.flat().some(v=>v!==null&&v!==''))
  throw new Error('Training detail append area occupied');
for(const part of execFileSync('/usr/bin/unzip',['-Z1',target],{encoding:'utf8'}).split('\n').filter(p=>/^xl\/tables\/.*\.xml$/.test(p))){
  const xml=execFileSync('/usr/bin/unzip',['-p',target,part],{encoding:'utf8'});
  if((xml.includes('name="TranslationReview"')||xml.includes('name="ExpandedSFTSteps"'))&&
    /<(?:\w+:)?filterColumn/.test(xml))throw new Error('Active table filter needs preservation');
}
function resizeTable(sheet,name,range){
  const t=sheet.tables.items.find(x=>x.name===name);if(!t)throw new Error('Missing table '+name);
  const settings={style:t.style,showHeaders:t.showHeaders,showTotals:t.showTotals,
    showBandedColumns:t.showBandedColumns,showFilterButton:t.showFilterButton};
  t.delete();const next=sheet.tables.add(range,true,name);
  for(const [key,val] of Object.entries(settings))if(val!==undefined)next[key]=val;
}
const font='Helvetica Neue';
const body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
const header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},
  wrapText:true,verticalAlignment:'center',rowHeight:44};
review.getRange('AB4:AB204').copyFrom(review.getRange('AA4:AA204'),'all');
review.getRange('AB4').values=[['扩大SFT 低学习率（所选6463步）']];
review.getRange('AB5:AB204').values=existing.slice(1).map(r=>[byId.get(r[10]).expanded_lr2p5e6]);
review.getRange('AB4').format=header;review.getRange('AB5:AB204').format=body;
review.getRange('AB:AB').format.columnWidth=38;
resizeTable(review,'TranslationReview','A4:AB204');
review.getRange('A2').values=[['同一200条开发验证文本；J列可填写人工评价。AB列为扩大SFT低学习率组所选译文。']];
for(let n=5;n<=204;n++){
  const cell=review.getRange(`AB${n}`),value=String(cell.values[0][0]??'');
  const lines=value.split('\n').reduce((count,line)=>count+
    Math.max(1,Math.ceil([...line].reduce((w,ch)=>w+(ch.codePointAt(0)>255?14:7),0)/266)),0);
  cell.format.rowHeight=Math.max(cell.format.rowHeight??0,Math.min(405,lines*16+24));
}

const first=12931,last=19393;
detail.getRange('A1').values=[['扩大SFT三组完整训练记录']];
detail.getRange('A2').values=[['fresh、continue、低学习率各6463步；K列为单步loss×监督token，曲线按监督token加权。']];
detail.getRange(`A${first}:K${last}`).values=logs.map(r=>['expanded_lr2p5e6',r.step,r.segment_id,
  r.loss,r.gradient_norm_before_clip,r.seconds,r.complete_tokens,r.supervised_tokens,
  r.peak_metal_gb,r.active_metal_gb,null]);
detail.getRange(`A${first}:K${last}`).format={font:{name:font,size:11,color:'#293647'},rowHeight:25};
detail.getRange(`D${first}:F${last}`).setNumberFormat('0.00000');
detail.getRange(`I${first}:K${last}`).setNumberFormat('0.00000');
detail.getRange(`K${first}:K${last}`).formulas=logs.map((r,i)=>[`=D${first+i}*H${first+i}`]);
resizeTable(detail,'ExpandedSFTSteps',`A4:K${last}`);

const sheet=wb.worksheets.add('扩大SFT低学习率');sheet.showGridLines=false;
sheet.getRange('A1:N160').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};
sheet.getRange('A:N').format.columnWidth=15;sheet.getRange('A:A').format.columnWidth=28;
sheet.getRange('A1').values=[['扩大SFT学习率对照']];sheet.getRange('A1').format.font={name:font,size:17,bold:true};
sheet.getRange('A2').values=[['从同一基座训练同6463条真实译文；相对fresh只将学习率5e-6改为2.5e-6。200条开发集。']];
sheet.getRange('A4:D4').values=[['系统','COMET','BLEU','chrF']];sheet.getRange('A4:D4').format=header;
const m=pair.aggregate_metrics;
sheet.getRange('A5:D7').values=[['扩大fresh（5e-6）',m.COMET.fresh,m.BLEU.fresh,m.chrF.fresh],
  ['低学习率（2.5e-6）',m.COMET.low_rate,m.BLEU.low_rate,m.chrF.low_rate],
  ['DeepSeek Flash',m.COMET.deepseek,m.BLEU.deepseek,m.chrF.deepseek]];
sheet.getRange('A5:D7').format={...body,rowHeight:35};sheet.getRange('B5:B7').setNumberFormat('0.00000');
sheet.getRange('C5:D7').setNumberFormat('0.000');
sheet.getRange('A9:J9').values=[['低学习率对照','COMET差','95%下界','95%上界',
  'BLEU差','95%下界','95%上界','chrF差','95%下界','95%上界']];sheet.getRange('A9:J9').format=header;
for(const [row,key,other]of [[10,'low_rate_minus_fresh',5],[11,'low_rate_minus_deepseek',7]]){
  const c=pair.contrasts[key];sheet.getRange(`A${row}:J${row}`).values=[[
    row===10?'低学习率−fresh':'低学习率−DeepSeek',null,...c.COMET.paired_group_bootstrap_95_percent,
    null,...c.BLEU.paired_group_bootstrap_95_percent,null,...c.chrF.paired_group_bootstrap_95_percent]];
  for(const [dst,src]of [['B','B'],['E','C'],['H','D']])
    sheet.getRange(`${dst}${row}`).formulas=[[`=${src}6-${src}${other}`]];
}
sheet.getRange('B10:D11').setNumberFormat('0.00000');sheet.getRange('E10:J11').setNumberFormat('0.000');
sheet.getRange('A13').values=[['区间基于21隔离组、2000次配对重采样；反复查看开发集，未经多重比较校正。']];
sheet.getRange('A15:C15').values=[['训练步数','验证loss','状态']];sheet.getRange('A15:C15').format=header;
const losses=[{step:0,loss:result.baseline_valid_loss},...result.checkpoints];
sheet.getRange('A16:C23').values=losses.map(r=>[r.step,r.loss,r.step===0?'训练前':
  r.step===result.selected_step?'所选':'未选']);sheet.getRange('B16:B23').setNumberFormat('0.00000');
sheet.getRange('F15:I15').values=[['运行记录','数值','运行记录','数值']];sheet.getRange('F15:I15').format=header;
sheet.getRange('F16:I20').values=[['更新步数',result.steps,'监督token',result.supervised_tokens_seen],
  ['所选步数',result.selected_step,'Metal峰值GB',result.peak_training_metal_gb],
  ['完整输出条数',result.translations,'达到生成上限',result.caps],
  ['空译文',result.empty,'重载loss差',result.reload_loss_difference],
  ['结构风险提示',result.format_risk_records,'训练token加权loss',result.training_token_weighted_loss]];
sheet.getRange('A25').values=[['训练明细保存6463步；以下训练曲线每100步汇总，最后一个窗口为63步。训练loss与翻译指标不同。']];

sheet.getRange('P80:R80').values=[['系统','COMET差','BLEU差']];
for(let i=0;i<3;i++)sheet.getRange(`P${81+i}:R${81+i}`).formulas=[[
  `=A${5+i}`,`=B${5+i}-$B$7`,`=C${5+i}-$C$7`]];
sheet.getRange('P90:Q90').values=[['结束步数','监督token加权loss']];
for(let w=0;w<65;w++){
  const row=91+w,a=first+w*100,b=Math.min(last,a+99),src="'扩大SFT训练明细'!";
  sheet.getRange(`P${row}`).values=[[String(Math.min(6463,(w+1)*100))]];
  sheet.getRange(`Q${row}`).formulas=[[`=SUM(${src}K${a}:K${b})/SUM(${src}H${a}:H${b})`]];
}
sheet.getRange('Q91:Q155').setNumberFormat('0.00000');
function chart(type,source,title,left,right,numberFormat){
  const c=sheet.charts.add(type,source);c.title=title;c.setPosition(left,right);
  c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.hasLegend=false;
  c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};
  c.yAxis={numberFormatCode:numberFormat,numberFormatSourceLinked:false,
    textStyle:{typeface:font,fontSize:10}};return c;
}
chart('bar',[sheet.getRange('P80:P83'),sheet.getRange('Q80:Q83')],
  'COMET差（系统−DeepSeek）','A28','G45','0.000');
chart('bar',[sheet.getRange('P80:P83'),sheet.getRange('R80:R83')],
  'BLEU差（系统−DeepSeek）','H28','N45','0.0');
chart('line',[sheet.getRange('A15:A23'),sheet.getRange('B15:B23')],
  '低学习率验证loss','A48','G65','0.00');
const trainChart=chart('line',[sheet.getRange('P90:P155'),sheet.getRange('Q90:Q155')],
  '低学习率训练loss（100步窗口）','H48','N65','0.00');
trainChart.xAxis={tickLabelInterval:5};

if(JSON.stringify({values:review.getRange('A4:AA204').values,
  formulas:review.getRange('A4:AA204').formulas})!==oldReview)
  throw new Error('Existing translations or J reviewer column changed');
const nowDetail={values:detail.getRange('A4:K12930').values,
  formulas:detail.getRange('A4:K12930').formulas};
if(JSON.stringify(nowDetail)!==oldDetail)throw new Error('Existing SFT training rows changed');
for(const [name,digest]of frozen)if(fingerprint(name)!==digest)
  throw new Error('Unrelated worksheet changed '+name);
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',
  options:{useRegex:true,maxResults:40},summary:'Expanded low learning rate formula scan'});
await fs.writeFile(path.join(folder,'expanded-low-lr-formula-scan.ndjson'),scan.ndjson);
async function render(sheetName,range,name){
  const blob=await wb.render({sheetName,range,scale:1,format:'png'});
  await fs.writeFile(path.join(folder,name),new Uint8Array(await blob.arrayBuffer()));
}
for(const [name,range,file]of [['逐条对照','AA4:AB7','review'],
  ['扩大SFT低学习率','A1:J23','matrix'],['扩大SFT低学习率','A28:N45','comparison-chart'],
  ['扩大SFT低学习率','A48:N65','loss-chart'],
  ['扩大SFT训练明细','A12928:K12934','detail-boundary']])
  await render(name,range,`expanded-low-lr-${file}.png`);
await(await SpreadsheetFile.exportXlsx(wb)).save(stage);
if(hash(await fs.readFile(target))!==prior)throw new Error('Workbook changed while staging');
await write(receiptPath,{status:'STAGED',utc:new Date().toISOString(),prior_sha256:prior,
  staged_sha256:hash(await fs.readFile(stage)),sources,added_translations:200,
  added_training_steps:6463,sheets:wb.worksheets.items.map(s=>s.name),
  chart_count:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),
  builder_sha256:hash(await fs.readFile(fileURLToPath(import.meta.url)))});
console.log(JSON.stringify({status:'STAGED',added_translations:200,added_training_steps:6463,
  sheets:wb.worksheets.items.length,charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)}));
