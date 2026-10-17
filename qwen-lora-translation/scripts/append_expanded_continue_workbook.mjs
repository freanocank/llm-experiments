import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const folder=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const target=path.join(folder,'实验记录与译文评价.xlsx');
const stage=path.join(folder,'.expanded-continue-staging.xlsx');
const receiptPath=path.join(folder,'expanded-continue-update-receipt.json');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=async(p,o)=>fs.writeFile(p,JSON.stringify(o,null,2)+'\n');
const report=path.join(root,'reports/sft-expanded-expanded_continue-20260923');
const matched=path.join(root,'reports/sft-expanded-matched-control-both-20260923');

if(process.argv.includes('--commit')){
  const receipt=await read(receiptPath);
  const check=await read(path.join(folder,'expanded-continue-preservation-check.json'));
  if(receipt.status!=='STAGED'||hash(await fs.readFile(target))!==receipt.prior_sha256||
    hash(await fs.readFile(stage))!==receipt.staged_sha256||check.errors.length||
    check.old_sha256!==receipt.prior_sha256||check.new_sha256!==receipt.staged_sha256)
    throw new Error('Staging or saved-file preservation check differs; reviewer workbook retained');
  await fs.mkdir(path.join(folder,'.backups'),{recursive:true});
  receipt.backup=path.join(folder,'.backups',`expanded-continue-${new Date().toISOString().replaceAll(':','-')}.xlsx.bak`);
  await fs.copyFile(target,receipt.backup,1);
  await fs.rename(stage,target);
  receipt.status='COMMITTED';receipt.committed_utc=new Date().toISOString();
  receipt.current_sha256=hash(await fs.readFile(target));
  await write(receiptPath,receipt);
  console.log(JSON.stringify({status:receipt.status,sha256:receipt.current_sha256,backup:receipt.backup}));
  process.exit(0);
}

const sourceReceipts=[];
for(const dir of [report,matched]){
  const filename='analysis-manifest.json',manifest=await read(path.join(dir,filename));
  for(const item of manifest.files){
    if(hash(await fs.readFile(path.join(dir,item.path)))!==item.sha256)
      throw new Error('Analysis source changed: '+item.path);
  }
  sourceReceipts.push({report:path.relative(root,dir),manifest_sha256:hash(await fs.readFile(path.join(dir,filename)))});
}
const summary=await read(path.join(report,'summary.json'));
const supplement=await read(path.join(matched,'summary.json'));
const rows=await read(path.join(report,'comparison.local.json'));
const logs=(await read(path.join(report,'training_steps.json'))).expanded_continue;
const result=summary.results.expanded_continue;
if(summary.records!==200||summary.groups!==21||supplement.status!=='COMPLETE'||
  rows.length!==200||new Set(rows.map(r=>r.segment_id)).size!==200||
  logs.length!==6463||logs.some((r,i)=>r.step!==i+1)||result.selected_step!==6463||
  result.reload_loss_difference!==0||result.translations!==200||result.caps!==0||result.empty!==0)
  throw new Error('Expanded continuation report is incomplete');
for(const metric of ['COMET','BLEU','chrF']){
  if(Math.abs(summary.aggregate_metrics[metric].expanded_continue-
    supplement.aggregate_metrics[metric].expanded_continue)>1e-10)
    throw new Error('Main and matched metrics differ');
}
const byId=new Map(rows.map(r=>[r.segment_id,r]));
const oldHash=hash(await fs.readFile(target));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(target));
const review=wb.worksheets.getItem('逐条对照');
const matrix=wb.worksheets.getItem('扩大SFT矩阵');
const detail=wb.worksheets.getItem('扩大SFT训练明细');
const font='Helvetica Neue';
const body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
const header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:44};
const oldReview=JSON.stringify({values:review.getRange('A4:V204').values,formulas:review.getRange('A4:V204').formulas});
const oldDetail=JSON.stringify({values:detail.getRange('A4:K6467').values,formulas:detail.getRange('A4:K6467').formulas});
const oldMatrix=JSON.stringify({values:matrix.getRange('A1:L28').values,formulas:matrix.getRange('A1:L28').formulas});
const oldSheets=wb.worksheets.items.map(s=>s.name);
const frozenNames=oldSheets.filter(n=>!['逐条对照','扩大SFT矩阵','扩大SFT训练明细'].includes(n));
const fingerprint=name=>{const s=wb.worksheets.getItem(name);return hash(Buffer.from(JSON.stringify({
  values:s.getUsedRange(true).values,formulas:s.getUsedRange(true).formulas,
  charts:s.charts.items.map(c=>[c.type,c.title.text,c.series.items.map(x=>[x.formula,x.categoryFormula])])
})));};
const frozen=new Map(frozenNames.map(n=>[n,fingerprint(n)]));
const existing=review.getRange('A4:V204').values;
if(existing[0][9]!=='我的评价'||existing[0][10]!=='条目ID'||
  review.getRange('W4:W204').values.flat().some(v=>v!==null&&v!==''))
  throw new Error('Review layout or empty append column differs');
for(const row of existing.slice(1)){
  const a=byId.get(row[10]);
  if(!a||a.source!==row[1]||a.reference!==row[2]||a.expanded_continue==='')
    throw new Error('Validation row or source/reference changed: '+row[10]);
}
if(matrix.getRange('A11:L11').values.flat().some(v=>v!==null&&v!==''))
  throw new Error('Expanded matrix row 11 already occupied');
if(detail.getRange('A6468:K6470').values.flat().some(v=>v!==null&&v!==''))
  throw new Error('Expanded SFT detail append area occupied');
for(const part of execFileSync('/usr/bin/unzip',['-Z1',target],{encoding:'utf8'}).split('\n').filter(p=>/^xl\/tables\/.*\.xml$/.test(p))){
  const xml=execFileSync('/usr/bin/unzip',['-p',target,part],{encoding:'utf8'});
  if((xml.includes('name="TranslationReview"')||xml.includes('name="ExpandedSFTSteps"'))&&
    /<(?:\w+:)?filterColumn/.test(xml))throw new Error('Active table filter needs preservation');
}
function resizeTable(sheet,name,range){
  const t=sheet.tables.items.find(x=>x.name===name);
  if(!t)throw new Error('Missing table '+name);
  const settings={style:t.style,showHeaders:t.showHeaders,showTotals:t.showTotals,
    showBandedColumns:t.showBandedColumns,showFilterButton:t.showFilterButton};
  t.delete();const next=sheet.tables.add(range,true,name);
  for(const [key,val] of Object.entries(settings))if(val!==undefined)next[key]=val;
}

review.getRange('W4:W204').copyFrom(review.getRange('V4:V204'),'all');
review.getRange('W4').values=[['扩大SFT continue（所选6463步）']];
review.getRange('W5:W204').values=existing.slice(1).map(r=>[byId.get(r[10]).expanded_continue]);
review.getRange('W4').format=header;
review.getRange('W5:W204').format=body;
review.getRange('W:W').format.columnWidth=38;
resizeTable(review,'TranslationReview','A4:W204');
review.getRange('A2').values=[['同一200条开发验证文本；J列可填写评价。V／W列分别为扩大SFT fresh／continue的所选译文。']];
for(let n=5;n<=204;n++){
  const cell=review.getRange(`W${n}`),text=String(cell.values[0][0]??'');
  const lines=text.split('\n').reduce((total,line)=>total+
    Math.max(1,Math.ceil([...line].reduce((w,ch)=>w+(ch.codePointAt(0)>255?14:7),0)/266)),0);
  cell.format.rowHeight=Math.max(cell.format.rowHeight??0,Math.min(405,lines*16+24));
}

const metrics=supplement.aggregate_metrics;
matrix.getRange('A2').values=[['fresh从基座训练；continue从已选小数据lr5e-6适配器续训。两组均使用同6463条真实项目文本，开发集200条。']];
matrix.getRange('A11:L11').values=[['扩大SFT continue','小数据适配器',6463,5e-6,8,6463,6463,
  result.selected_valid_loss,metrics.COMET.expanded_continue,metrics.BLEU.expanded_continue,
  metrics.chrF.expanded_continue,'验证loss最低']];
matrix.getRange('A11:L11').format={...body,rowHeight:38};
matrix.getRange('D11').setNumberFormat('0.00E+00');
matrix.getRange('H11:I11').setNumberFormat('0.00000');
matrix.getRange('J11:K11').setNumberFormat('0.000');
matrix.getRange('A13').values=[['来源：扩大fresh／continue完整200条分析及同学习率对照补充；QE筛选并非人工译文认证。']];
matrix.getRange('X166:AA166').formulas=[['=A11','=I11-$I$10','=J11-$J$10','=K11-$K$10']];
for(const chart of matrix.charts.items.slice(0,3)){
  for(const series of chart.series.items){
    series.formula=series.formula.replace('$165','$166');
    series.categoryFormula=series.categoryFormula.replace('$165','$166');
  }
}

const first=6468,last=12930;
detail.getRange('A1').values=[['扩大SFT fresh与continue完整训练记录']];
detail.getRange('A2').values=[['两组各6463步。K列=loss×监督token，窗口曲线按监督token加权；各组单步原始loss保留。']];
detail.getRange(`A${first}:K${last}`).values=logs.map(r=>['expanded_continue',r.step,r.segment_id,r.loss,
  r.gradient_norm_before_clip,r.seconds,r.complete_tokens,r.supervised_tokens,
  r.peak_metal_gb,r.active_metal_gb,null]);
detail.getRange(`A${first}:K${last}`).format={font:{name:font,size:11,color:'#293647'},rowHeight:25};
detail.getRange(`D${first}:F${last}`).setNumberFormat('0.00000');
detail.getRange(`I${first}:K${last}`).setNumberFormat('0.00000');
detail.getRange(`K${first}:K${last}`).formulas=logs.map((r,i)=>[`=D${i+first}*H${i+first}`]);
resizeTable(detail,'ExpandedSFTSteps',`A4:K${last}`);

const overview=wb.worksheets.add('扩大SFT续训矩阵');
overview.showGridLines=false;
overview.getRange('A1:N160').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};
overview.getRange('A:N').format.columnWidth=14;
overview.getRange('A:A').format.columnWidth=28;
overview.getRange('A1').values=[['扩大SFT续训']];
overview.getRange('A1').format.font={name:font,size:17,bold:true};
overview.getRange('A2').values=[['从原小数据lr5e-6适配器开始，重建优化器；再训练6463条。验证loss选点；同200条开发集评分。']];
overview.getRange('A4:D4').values=[['系统','COMET','BLEU','chrF']];overview.getRange('A4:D4').format=header;
const systems=[['小语料lr5e-6','lr5e6'],['扩大fresh','expanded_fresh'],
  ['扩大continue','expanded_continue'],['DeepSeek Flash','deepseek']];
overview.getRange('A5:D8').values=systems.map(([name,key])=>[name,...['COMET','BLEU','chrF'].map(m=>metrics[m][key])]);
overview.getRange('A5:D8').format={...body,rowHeight:34};
overview.getRange('B5:B8').setNumberFormat('0.00000');overview.getRange('C5:D8').setNumberFormat('0.000');
overview.getRange('A10').values=[['以下区间是21隔离组、2000次配对重采样的描述值；重复查看开发集，未作多重比较校正。']];
overview.getRange('A11:J11').values=[['对照（continue−右）','COMET差','95%下界','95%上界','BLEU差','95%下界','95%上界','chrF差','95%下界','95%上界']];
overview.getRange('A11:J11').format=header;
for(const [row,key,label,other] of [[12,'expanded_continue_minus_lr5e6','小数据lr5e-6',5],
  [13,'expanded_continue_minus_expanded_fresh','扩大fresh',6],
  [14,'expanded_continue_minus_deepseek','DeepSeek',8]]){
  const c=supplement.contrasts[key];
  overview.getRange(`A${row}:J${row}`).values=[[`continue − ${label}`,null,
    ...c.COMET.paired_group_bootstrap_95_percent,null,...c.BLEU.paired_group_bootstrap_95_percent,
    null,...c.chrF.paired_group_bootstrap_95_percent]];
  for(const [dst,src]of [['B','B'],['E','C'],['H','D']])
    overview.getRange(`${dst}${row}`).formulas=[[`=${src}7-${src}${other}`]];
}
overview.getRange('B12:D14').setNumberFormat('0.00000');
overview.getRange('E12:J14').setNumberFormat('0.000');
overview.getRange('A16').values=[['continue的前1006步已用于开发集选点；与fresh的差异不能单独归因于初始化。最终test/challenge未用。']];
overview.getRange('A18:C18').values=[['训练步数','验证loss','用途']];overview.getRange('A18:C18').format=header;
const losses=[{step:0,loss:result.baseline_valid_loss},...result.checkpoints];
overview.getRange('A19:C26').values=losses.map(r=>[r.step,r.loss,r.step===0?'初始，不参与选点':
  r.step===result.selected_step?'所选检查点':'未选检查点']);
overview.getRange('B19:B26').setNumberFormat('0.00000');overview.getRange('C:C').format.columnWidth=19;
overview.getRange('F18:I18').values=[['运行记录','数值','运行记录','数值']];overview.getRange('F18:I18').format=header;
overview.getRange('F19:I23').values=[['监督token',result.supervised_tokens_seen,'训练更新秒数',result.training_update_seconds],
  ['所选步数',result.selected_step,'Metal峰值GB',result.peak_training_metal_gb],
  ['输出条数',result.translations,'达到生成上限',result.caps],
  ['空译文',result.empty,'重载loss差',result.reload_loss_difference],
  ['结构风险提示',result.format_risk_records,'训练token加权loss',result.training_token_weighted_loss]];
overview.getRange('G19:G23').setNumberFormat('#,##0');
overview.getRange('I19').setNumberFormat('#,##0.0');
overview.getRange('I20').setNumberFormat('0.00');
overview.getRange('I21').setNumberFormat('#,##0');
overview.getRange('I22').setNumberFormat('0.00E+00');
overview.getRange('I23').setNumberFormat('0.00000');
overview.getRange('A27').values=[['训练明细覆盖全部6463步；以下训练曲线按100步窗口汇总，末窗口63步。并发耗时不作为独立能效基准。']];

overview.getRange('P80:R80').values=[['系统','COMET差','BLEU差']];
for(let i=0;i<4;i++)overview.getRange(`P${81+i}:R${81+i}`).formulas=[[
  `=A${5+i}`,`=B${5+i}-$B$8`,`=C${5+i}-$C$8`]];
overview.getRange('P90:Q90').values=[['结束步数','训练token加权loss']];
for(let w=0;w<65;w++){
  const row=91+w,a=first+w*100,b=Math.min(last,a+99),s="'扩大SFT训练明细'!";
  overview.getRange(`P${row}`).values=[[String(Math.min(6463,(w+1)*100))]];
  overview.getRange(`Q${row}`).formulas=[[`=SUM(${s}K${a}:K${b})/SUM(${s}H${a}:H${b})`]];
}
overview.getRange('Q91:Q155').setNumberFormat('0.00000');
function chart(type,source,title,left,right,format){
  const c=overview.charts.add(type,source);c.title=title;c.setPosition(left,right);
  c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.hasLegend=false;
  c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};
  c.yAxis={numberFormatCode:format,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};
  return c;
}
chart('bar',[overview.getRange('P80:P84'),overview.getRange('Q80:Q84')],
  'COMET差（系统−DeepSeek）','A29','G46','0.000');
chart('bar',[overview.getRange('P80:P84'),overview.getRange('R80:R84')],
  'BLEU差（系统−DeepSeek）','H29','N46','0.0');
chart('line',[overview.getRange('A18:A26'),overview.getRange('B18:B26')],
  'continue验证loss','A49','G66','0.00');
const trainChart=chart('line',[overview.getRange('P90:P155'),overview.getRange('Q90:Q155')],
  'continue训练loss（100步窗口）','H49','N66','0.00');
trainChart.xAxis={tickLabelInterval:5};

if(JSON.stringify({values:review.getRange('A4:V204').values,formulas:review.getRange('A4:V204').formulas})!==oldReview)
  throw new Error('Prior translation cells or J reviewer column changed');
if(JSON.stringify({values:detail.getRange('A4:K6467').values,formulas:detail.getRange('A4:K6467').formulas})!==oldDetail)
  throw new Error('Fresh training rows changed');
const before=JSON.parse(oldMatrix),after={values:matrix.getRange('A1:L28').values,
  formulas:matrix.getRange('A1:L28').formulas};
for(const row of [2,11,13]){after.values[row-1]=before.values[row-1];after.formulas[row-1]=before.formulas[row-1];}
if(JSON.stringify(after)!==oldMatrix)throw new Error('Prior expanded SFT matrix changed outside intended cells');
for(const name of frozenNames)if(fingerprint(name)!==frozen.get(name))
  throw new Error('Unrelated sheet changed: '+name);

const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',
  options:{useRegex:true,maxResults:40},summary:'Expanded continuation formula scan'});
await fs.writeFile(path.join(folder,'expanded-continue-formula-scan.ndjson'),scan.ndjson);
async function render(sheetName,range,name){
  const blob=await wb.render({sheetName,range,scale:1,format:'png'});
  await fs.writeFile(path.join(folder,name),new Uint8Array(await blob.arrayBuffer()));
}
for(const [sheet,range,name] of [['逐条对照','V4:W7','review'],
  ['扩大SFT矩阵','A1:L14','fresh-matrix'],['扩大SFT续训矩阵','A1:J26','matrix'],
  ['扩大SFT续训矩阵','A29:N46','charts-comparison'],
  ['扩大SFT续训矩阵','A49:N66','charts-loss'],
  ['扩大SFT训练明细','A6465:K6471','detail-boundary']])
  await render(sheet,range,`expanded-continue-${name}.png`);
await(await SpreadsheetFile.exportXlsx(wb)).save(stage);
if(hash(await fs.readFile(target))!==oldHash)throw new Error('Reviewer workbook changed during staging');
await write(receiptPath,{status:'STAGED',utc:new Date().toISOString(),prior_sha256:oldHash,
  staged_sha256:hash(await fs.readFile(stage)),sources:sourceReceipts,added_translations:200,
  added_training_steps:6463,sheets:wb.worksheets.items.map(s=>s.name),
  chart_count:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),
  builder_sha256:hash(await fs.readFile(fileURLToPath(import.meta.url)))});
console.log(JSON.stringify({status:'STAGED',old_sha256:oldHash,new_sheets:wb.worksheets.items.length,
  charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)}));
