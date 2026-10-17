import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const folder=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const target=path.join(folder,'实验记录与译文评价.xlsx');
const stage=path.join(folder,'.expanded-depth32-rank16-staging.xlsx');
const receiptPath=path.join(folder,'expanded-depth32-rank16-update-receipt.json');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=async(p,o)=>fs.writeFile(p,JSON.stringify(o,null,2)+'\n');

if(process.argv.includes('--commit')){
  const receipt=await read(receiptPath);
  const check=await read(path.join(folder,'expanded-depth32-rank16-preservation-check.json'));
  if(receipt.status!=='STAGED'||hash(await fs.readFile(target))!==receipt.prior_sha256||
    hash(await fs.readFile(stage))!==receipt.staged_sha256||check.errors.length||
    check.old_sha256!==receipt.prior_sha256||check.new_sha256!==receipt.staged_sha256)
    throw new Error('Workbook or staged verification changed; reviewer file retained');
  await fs.mkdir(path.join(folder,'.backups'),{recursive:true});
  receipt.backup=path.join(folder,'.backups',`expanded-depth32-rank16-${new Date().toISOString().replaceAll(':','-')}.xlsx.bak`);
  await fs.copyFile(target,receipt.backup,1);await fs.rename(stage,target);
  receipt.status='COMMITTED';receipt.committed_utc=new Date().toISOString();
  receipt.current_sha256=hash(await fs.readFile(target));await write(receiptPath,receipt);
  console.log(JSON.stringify({status:receipt.status,sha256:receipt.current_sha256,backup:receipt.backup}));
  process.exit(0);
}

const report=path.join(root,'reports/sft-expanded-expanded_depth32_rank16-20260923');
const paired=path.join(root,'reports/sft-expanded-depth32-rank16-vs-rank8-20260923');
const repeats=path.join(root,'reports/deepseek-repeat-scores-20260923');
const sources=[];
for(const dir of [report,paired,repeats]){
  const name=dir===paired?'manifest.json':'analysis-manifest.json';
  const manifest=await read(path.join(dir,name));
  for(const item of manifest.files)
    if(hash(await fs.readFile(path.join(dir,item.path)))!==item.sha256)
      throw new Error('Source report changed: '+item.path);
  sources.push({report:path.relative(root,dir),manifest_sha256:hash(await fs.readFile(path.join(dir,name)))});
}
const summary=await read(path.join(report,'summary.json'));
const pair=await read(path.join(paired,'summary.json'));
const ten=await read(path.join(repeats,'summary.json'));
const rows=await read(path.join(report,'comparison.local.json'));
const logs=(await read(path.join(report,'training_steps.json'))).expanded_depth32_rank16;
const result=summary.results.expanded_depth32_rank16;
if(summary.records!==200||summary.groups!==21||pair.records!==200||pair.groups!==21||
  ten.new_complete_rounds!==10||ten.records_per_round!==200||
  pair.candidate_arm!=='expanded_depth32_rank16'||pair.control_arm!=='expanded_depth32'||
  rows.length!==200||new Set(rows.map(r=>r.segment_id)).size!==200||
  logs.length!==6463||logs.some((r,i)=>r.step!==i+1)||result.selected_step!==6463||
  result.translations!==200||result.caps!==0||result.empty!==0||
  result.reload_loss_difference!==0||!result.reload_greedy_equal||!result.base_weight_unchanged)
  throw new Error('All-32-block rank16 run or report is incomplete');
for(const metric of ['COMET','BLEU','chrF'])
  if(Math.abs(summary.aggregate_metrics[metric].expanded_depth32_rank16-pair.aggregate_metrics[metric].candidate)>1e-10)
    throw new Error('Main and paired metrics differ');
const byId=new Map(rows.map(r=>[r.segment_id,r]));
const prior=hash(await fs.readFile(target));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(target));
const review=wb.worksheets.getItem('逐条对照');
const oldNames=wb.worksheets.items.map(s=>s.name);
if(oldNames.length!==27||wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)!==72||
  oldNames.includes('扩大SFT全32层rank16')||oldNames.includes('扩大SFT全32层rank16明细'))
  throw new Error('Unexpected workbook generation');
const oldReview=JSON.stringify({values:review.getRange('A4:AI204').values,
  formulas:review.getRange('A4:AI204').formulas});
const priorRows=review.getRange('A4:AI204').values;
if(priorRows[0][9]!=='我的评价'||priorRows[0][10]!=='条目ID'||
  review.getRange('AJ4:AJ204').values.flat().some(v=>v!==null&&v!==''))
  throw new Error('Reviewer layout or append column occupied');
for(const row of priorRows.slice(1)){
  const source=byId.get(row[10]);
  if(!source||source.source!==row[1]||source.reference!==row[2]||!source.expanded_depth32_rank16)
    throw new Error('ID/source/reference mismatch '+row[10]);
}
const fingerprint=name=>{const s=wb.worksheets.getItem(name);return hash(Buffer.from(JSON.stringify({
  values:s.getUsedRange(true).values,formulas:s.getUsedRange(true).formulas,
  charts:s.charts.items.map(c=>[c.type,c.title.text,c.series.items.map(x=>[x.formula,x.categoryFormula])])
})));};
const frozen=new Map(oldNames.filter(n=>n!=='逐条对照').map(n=>[n,fingerprint(n)]));
for(const part of execFileSync('/usr/bin/unzip',['-Z1',target],{encoding:'utf8'}).split('\n').filter(p=>/^xl\/tables\/.*\.xml$/.test(p))){
  const xml=execFileSync('/usr/bin/unzip',['-p',target,part],{encoding:'utf8'});
  if(xml.includes('name="TranslationReview"')&&/<(?:\w+:)?filterColumn/.test(xml))
    throw new Error('Active reviewer filter needs preservation');
}
const font='Helvetica Neue';
const header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},
  wrapText:true,verticalAlignment:'center',rowHeight:44};
const body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
review.getRange('AJ4:AJ204').copyFrom(review.getRange('AI4:AI204'),'all');
review.getRange('AJ4').values=[['扩大SFT全32层rank16（所选6463步）']];
review.getRange('AJ5:AJ204').values=priorRows.slice(1).map(r=>[byId.get(r[10]).expanded_depth32_rank16]);
review.getRange('AJ4').format=header;review.getRange('AJ5:AJ204').format=body;
review.getRange('AJ:AJ').format.columnWidth=38;
const table=review.tables.items.find(t=>t.name==='TranslationReview');
if(!table)throw new Error('Review table absent');
const settings={style:table.style,showHeaders:table.showHeaders,showTotals:table.showTotals,
  showBandedColumns:table.showBandedColumns,showFilterButton:table.showFilterButton};
table.delete();const next=review.tables.add('A4:AJ204',true,'TranslationReview');
for(const [key,value]of Object.entries(settings))if(value!==undefined)next[key]=value;
review.getRange('A2').values=[['同一200条开发验证文本；J列可填写人工评价。AJ列为全32层rank16所选译文。']];
for(let n=5;n<=204;n++){
  const cell=review.getRange(`AJ${n}`),value=String(cell.values[0][0]??'');
  const lines=value.split('\n').reduce((count,line)=>count+
    Math.max(1,Math.ceil([...line].reduce((w,ch)=>w+(ch.codePointAt(0)>255?14:7),0)/266)),0);
  cell.format.rowHeight=Math.max(cell.format.rowHeight??0,Math.min(405,lines*16+24));
}

const matrix=wb.worksheets.add('扩大SFT全32层rank16');matrix.showGridLines=false;
matrix.getRange('A1:N160').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};
matrix.getRange('A:N').format.columnWidth=15;matrix.getRange('A:A').format.columnWidth=29;
matrix.getRange('A1').values=[['全32层 LoRA rank 对照']];matrix.getRange('A1').format.font={name:font,size:17,bold:true};
matrix.getRange('A2').values=[['同6463条真实译文／相同顺序／同一基座／全32层；仅将rank8改为rank16。200条开发验证。']];
matrix.getRange('A4:D4').values=[['系统','COMET','BLEU','chrF']];matrix.getRange('A4:D4').format=header;
const metrics=pair.aggregate_metrics;
matrix.getRange('A5:D8').values=[['全32层 rank8',metrics.COMET.control,metrics.BLEU.control,metrics.chrF.control],
  ['全32层 rank16',metrics.COMET.candidate,metrics.BLEU.candidate,metrics.chrF.candidate],
  ['DeepSeek Flash 原单轮',metrics.COMET.deepseek,metrics.BLEU.deepseek,metrics.chrF.deepseek],
  ['DeepSeek Flash 另十轮均值',ten.ten_round_statistics.COMET.mean,ten.ten_round_statistics.BLEU.mean,
    ten.ten_round_statistics.chrF.mean]];
matrix.getRange('A5:D8').format={...body,rowHeight:35};matrix.getRange('B5:B8').setNumberFormat('0.00000');
matrix.getRange('C5:D8').setNumberFormat('0.000');
matrix.getRange('A9:J9').values=[['rank对照','COMET差','95%下界','95%上界',
  'BLEU差','95%下界','95%上界','chrF差','95%下界','95%上界']];matrix.getRange('A9:J9').format=header;
for(const [row,key,other]of [[10,'candidate_minus_control',5],[11,'candidate_minus_deepseek',7]]){
  const c=pair.contrasts[key];matrix.getRange(`A${row}:J${row}`).values=[[
    row===10?'rank16−rank8':'rank16−DeepSeek',null,...c.COMET.paired_group_bootstrap_95_percent,
    null,...c.BLEU.paired_group_bootstrap_95_percent,null,...c.chrF.paired_group_bootstrap_95_percent]];
  for(const [dst,src]of [['B','B'],['E','C'],['H','D']])
    matrix.getRange(`${dst}${row}`).formulas=[[`=${src}6-${src}${other}`]];
}
matrix.getRange('B10:D11').setNumberFormat('0.00000');matrix.getRange('E10:J11').setNumberFormat('0.000');
matrix.getRange('A12').values=[['rank16−十轮均值']];
for(const [dst,src]of [['B','B'],['E','C'],['H','D']])
  matrix.getRange(`${dst}12`).formulas=[[`=${src}6-${src}8`]];
matrix.getRange('B12').setNumberFormat('0.00000');matrix.getRange('E12').setNumberFormat('0.000');
matrix.getRange('H12').setNumberFormat('0.000');
matrix.getRange('A13').values=[['区间：21隔离组、2000次配对重采样；反复查看开发集，未经多重比较校正。']];
matrix.getRange('A15:C15').values=[['训练步数','验证loss','状态']];matrix.getRange('A15:C15').format=header;
const losses=[{step:0,loss:result.baseline_valid_loss},...result.checkpoints];
matrix.getRange('A16:C23').values=losses.map(r=>[r.step,r.loss,r.step===0?'训练前':
  r.step===result.selected_step?'所选':'未选']);matrix.getRange('B16:B23').setNumberFormat('0.00000');
matrix.getRange('F15:I15').values=[['运行记录','数值','运行记录','数值']];matrix.getRange('F15:I15').format=header;
matrix.getRange('F16:I20').values=[['更新步数',result.steps,'监督token',result.supervised_tokens_seen],
  ['所选步数',result.selected_step,'Metal峰值GB',result.peak_training_metal_gb],
  ['完整输出条数',result.translations,'达到生成上限',result.caps],
  ['空译文',result.empty,'重载loss差',result.reload_loss_difference],
  ['结构风险提示',result.format_risk_records,'训练token加权loss',result.training_token_weighted_loss]];
matrix.getRange('A25').values=[['训练明细6463步；曲线每100步按监督token加权，末窗口仅63步。loss不能代替翻译质量。']];
matrix.getRange('A26').values=[['十轮均值无配对区间；最终test／challenge未用；J列留给项目成员逐条评价。']];
matrix.getRange('A68').values=[['来源：本组完整200条评分及配对分析、DeepSeek另十轮完整评分；运行ID为2026-09-23_sft_expanded_depth32_rank16_02。']];

const detail=wb.worksheets.add('扩大SFT全32层rank16明细');detail.showGridLines=false;
detail.getRange('A1:K6467').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};
detail.getRange('A:K').format.columnWidth=16;detail.getRange('A:A').format.columnWidth=28;
detail.getRange('C:C').format.columnWidth=34;
detail.getRange('A1').values=[['全32层 rank16：6463步训练明细']];
detail.getRange('A1').format.font={name:font,size:17,bold:true};
detail.getRange('A2').values=[['每步保留loss、梯度、耗时、token和Metal内存；K列为loss×监督token。']];
detail.getRange('A4:K4').values=wb.worksheets.getItem('扩大SFT训练明细').getRange('A4:K4').values;
detail.getRange('A4:K4').format=header;
detail.getRange('A5:K6467').values=logs.map(r=>['expanded_depth32_rank16',r.step,r.segment_id,
  r.loss,r.gradient_norm_before_clip,r.seconds,r.complete_tokens,r.supervised_tokens,
  r.peak_metal_gb,r.active_metal_gb,null]);
detail.getRange('A5:K6467').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};
detail.getRange('D5:F6467').setNumberFormat('0.00000');detail.getRange('I5:K6467').setNumberFormat('0.00000');
detail.getRange('K5:K6467').formulas=logs.map((r,i)=>[`=D${i+5}*H${i+5}`]);
detail.tables.add('A4:K6467',true,'ExpandedDepth32Rank16Steps');detail.freezePanes.freezeRows(4);

matrix.getRange('P80:R80').values=[['系统','COMET差','BLEU差']];
for(const [i,sourceRow] of [5,6,8].entries())matrix.getRange(`P${81+i}:R${81+i}`).formulas=[[
  `=A${sourceRow}`,`=B${sourceRow}-$B$8`,`=C${sourceRow}-$C$8`]];
matrix.getRange('P90:Q90').values=[['结束步数','监督token加权loss']];
for(let w=0;w<65;w++){
  const row=91+w,first=5+w*100,last=Math.min(6467,first+99),src="'扩大SFT全32层rank16明细'!";
  matrix.getRange(`P${row}`).values=[[String(Math.min(6463,(w+1)*100))]];
  matrix.getRange(`Q${row}`).formulas=[[`=SUM(${src}K${first}:K${last})/SUM(${src}H${first}:H${last})`]];
}
matrix.getRange('Q91:Q155').setNumberFormat('0.00000');
function chart(type,source,title,left,right,format){
  const c=matrix.charts.add(type,source);c.title=title;c.setPosition(left,right);
  c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.hasLegend=false;
  c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};
  c.yAxis={numberFormatCode:format,numberFormatSourceLinked:false,
    textStyle:{typeface:font,fontSize:10}};return c;
}
chart('bar',[matrix.getRange('P80:P83'),matrix.getRange('Q80:Q83')],
  'COMET差（系统−DeepSeek十轮均值）','A28','G45','0.000');
chart('bar',[matrix.getRange('P80:P83'),matrix.getRange('R80:R83')],
  'BLEU差（系统−DeepSeek十轮均值）','H28','N45','0.0');
chart('line',[matrix.getRange('A15:A23'),matrix.getRange('B15:B23')],
  'rank16验证loss','A48','G65','0.00');
const trainChart=chart('line',[matrix.getRange('P90:P155'),matrix.getRange('Q90:Q155')],
  'rank16训练loss（100步窗口）','H48','N65','0.00');trainChart.xAxis={tickLabelInterval:5};

if(JSON.stringify({values:review.getRange('A4:AI204').values,
  formulas:review.getRange('A4:AI204').formulas})!==oldReview)
  throw new Error('Prior translations or J reviewer column changed');
for(const [name,digest]of frozen)if(fingerprint(name)!==digest)
  throw new Error('Unrelated worksheet changed '+name);
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',
  options:{useRegex:true,maxResults:40},summary:'All-32-block rank16 formula scan'});
await fs.writeFile(path.join(folder,'expanded-depth32-rank16-formula-scan.ndjson'),scan.ndjson);
async function render(sheetName,range,name){const blob=await wb.render({sheetName,range,scale:1,format:'png'});
  await fs.writeFile(path.join(folder,name),new Uint8Array(await blob.arrayBuffer()));}
for(const [sheet,range,name]of [['逐条对照','AI4:AJ7','review'],
  ['扩大SFT全32层rank16','A1:J23','matrix'],['扩大SFT全32层rank16','A28:N45','comparison-chart'],
  ['扩大SFT全32层rank16','A48:N65','loss-chart'],['扩大SFT全32层rank16明细','A1:K7','detail']])
  await render(sheet,range,`expanded-depth32-rank16-${name}.png`);
await(await SpreadsheetFile.exportXlsx(wb)).save(stage);
if(hash(await fs.readFile(target))!==prior)throw new Error('Workbook changed while staging');
await write(receiptPath,{status:'STAGED',utc:new Date().toISOString(),prior_sha256:prior,
  staged_sha256:hash(await fs.readFile(stage)),sources,added_translations:200,
  added_training_steps:6463,selected_step:6463,sheets:wb.worksheets.items.map(s=>s.name),
  chart_count:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),
  builder_sha256:hash(await fs.readFile(fileURLToPath(import.meta.url)))});
console.log(JSON.stringify({status:'STAGED',added_translations:200,added_training_steps:6463,
  sheets:wb.worksheets.items.length,charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)}));
