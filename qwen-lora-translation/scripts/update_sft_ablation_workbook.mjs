import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {SpreadsheetFile,FileBlob} from '@oai/artifact-tool';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const folder=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const target=path.join(folder,'实验记录与译文评价.xlsx');
const report=path.join(root,'reports/sft-ablation-2026-09-22');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const oldBytes=await fs.readFile(target),oldHash=hash(oldBytes);
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(target));
if(process.argv.includes('--render-parameter-charts')){
  for(const [range,file]of [['A23:N39','ablation-charts.png'],['A42:N79','ablation-training-charts.png']]){
    const preview=await wb.render({sheetName:'SFT参数矩阵',range,scale:1,format:'png'});
    await fs.writeFile(path.join(folder,file),new Uint8Array(await preview.arrayBuffer()));
  }
  console.log('Parameter charts rendered from saved workbook');process.exit(0);
}
function addChart(sheet,item){
  const font='Helvetica Neue';
  // Scatter export drops x coordinates in this runtime. Range-backed lines
  // retain category bindings; explicitly label the equally spaced samples.
  const ch=sheet.charts.add('line',item.source);ch.setPosition(...item.position);
  ch.title=item.type==='scatter'?item.title+'（采样点等距）':item.title;
  ch.titleTextStyle.typeface=font;ch.titleTextStyle.fontSize=13;ch.hasLegend=item.type==='scatter';
  ch.xAxis={textStyle:{typeface:font,fontSize:10},axisType:'textAxis'};
  ch.yAxis={numberFormatCode:item.format,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};
  if(item.type==='scatter')ch.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};
}
if(process.argv.includes('--repair-comet-chart')){
  const matrix=wb.worksheets.getItem('SFT参数矩阵'),detail=wb.worksheets.getItem('SFT参数训练明细');
  const cells=()=>JSON.stringify(wb.worksheets.items.map(s=>[s.name,s.getUsedRange(true).values,s.getUsedRange(true).formulas]));
  // Preserve all charts outside the newly authored parameter matrix.
  const charts=()=>JSON.stringify(wb.worksheets.items.filter(s=>s.name!=='SFT参数矩阵').map(s=>[s.name,s.charts.items.map(c=>[c.type,c.title.text,c.series.items.map(x=>[x.formula,c.type==='scatter'?'':x.categoryFormula])])]));
  const beforeCells=cells(),beforeCharts=charts();
  // This runtime documents no value-axis bounds setter or single-chart
  // replacement. Recreate only this new chart group with the same source
  // ranges; use line charts with explicit categorical spacing.
  matrix.charts.deleteAll();
  for(const item of [
    {type:'line',title:'COMET（纵轴局部放大）',source:matrix.getRange('U4:V7'),position:['A23','G39'],format:'0.000'},
    {type:'scatter',title:'验证loss',source:matrix.getRange('P4:S10'),position:['H23','N39'],format:'0.00'},
    {type:'scatter',title:'训练loss（100步加权）',source:detail.getRange('L4:O15'),position:['A42','G59'],format:'0.00'},
    {type:'scatter',title:'更新耗时（秒／步，100步平均）',source:detail.getRange('Q4:T15'),position:['H42','N59'],format:'0.00'},
    {type:'scatter',title:'裁剪前梯度范数（100步平均）',source:detail.getRange('V4:Y15'),position:['A62','G79'],format:'0.0'},
    {type:'scatter',title:'累计Metal峰值（GB）',source:detail.getRange('AA4:AD15'),position:['H62','N79'],format:'0.00'}
  ])addChart(matrix,item);
  if(cells()!==beforeCells||charts()!==beforeCharts){
    console.log(JSON.stringify({cells_changed:cells()!==beforeCells,before:JSON.parse(beforeCharts).filter(r=>r[0]==='SFT参数矩阵'),after:JSON.parse(charts()).filter(r=>r[0]==='SFT参数矩阵')}));
    throw new Error('Chart repair changed cells or other chart bindings');
  }
  const preview=await wb.render({sheetName:'SFT参数矩阵',range:'A23:N39',scale:1,format:'png'});
  await fs.writeFile(path.join(folder,'ablation-charts.png'),new Uint8Array(await preview.arrayBuffer()));
  const stamp=new Date().toISOString().replaceAll(':','-').replaceAll('.','-');
  const temp=path.join(folder,'.ablation-updating.xlsx');await(await SpreadsheetFile.exportXlsx(wb)).save(temp);
  if(hash(await fs.readFile(target))!==oldHash)throw new Error('Workbook changed during chart repair');
  await fs.writeFile(path.join(folder,'.backups',`${stamp}.xlsx.bak`),oldBytes);await fs.rename(temp,target);
  const record={updated_utc:new Date().toISOString(),prior_sha256:oldHash,current_sha256:hash(await fs.readFile(target)),repair:'Six parameter charts exported as range-backed lines; COMET zoom explicit, step samples equally spaced and labeled; native scatter x-coordinate export unavailable',all_cells_and_formulas_unchanged:true,other_chart_bindings_unchanged:true};
  await fs.writeFile(path.join(folder,`ablation-chart-repair-${stamp}.json`),JSON.stringify(record,null,2)+'\n');console.log(JSON.stringify(record));process.exit(0);
}
if(process.argv.includes('--inspect-factorial')){
  for(const [sheetName,range,file]of [['SFT参数矩阵','A1:N21','factorial-before-matrix.png'],['SFT参数矩阵','A23:N39','factorial-before-charts.png']]){
    const blob=await wb.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(folder,file),new Uint8Array(await blob.arrayBuffer()));
  }
  console.log((await wb.inspect({kind:'table',range:'SFT参数矩阵!A4:N8',include:'values,formulas',tableMaxRows:5,tableMaxCols:14,maxChars:2500})).ndjson);
  process.exit(0);
}
if(process.argv.includes('--repair-factorial-format')){
  const content=()=>JSON.stringify(wb.worksheets.items.map(s=>[s.name,s.getUsedRange(true).values,s.getUsedRange(true).formulas,s.charts.items.map(c=>[c.type,c.title.text,c.series.items.map(x=>[x.formula,x.categoryFormula])])]));
  const before=content(),review=wb.worksheets.getItem('逐条对照'),matrix=wb.worksheets.getItem('SFT参数矩阵');
  const header={fill:'#2D5278',font:{name:'Helvetica Neue',size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:44};
  review.getRange('Q4').format=header;
  review.getRange('Q5:Q204').format={font:{name:'Helvetica Neue',size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
  for(let i=5;i<=204;i++){
    const cell=review.getRange(`Q${i}`),text=String(cell.values[0][0]??'');
    const lines=text.split('\n').reduce((n,l)=>n+Math.max(1,Math.ceil([...l].reduce((s,c)=>s+(c.codePointAt(0)>255?14:7),0)/(38*7))),0);
    cell.format.rowHeight=Math.max(cell.format.rowHeight??0,Math.min(405,lines*16+24));
  }
  matrix.getRange('A8:N8').format={font:{name:'Helvetica Neue',size:11,color:'#293647'},wrapText:true,verticalAlignment:'top',rowHeight:75};
  matrix.getRange('C8').setNumberFormat('0.0E+00');matrix.getRange('D8:F8').setNumberFormat('0.0000');matrix.getRange('G8:H8').setNumberFormat('0.00');matrix.getRange('J8:K8').setNumberFormat('0.00');matrix.getRange('L8').setNumberFormat('#,##0');
  matrix.getRange('A91:J91').format=header;
  if(content()!==before)throw new Error('Formatting repair changed values, formulas or charts');
  for(const [sheetName,range,file]of [['SFT参数矩阵','A1:N21','factorial-matrix.png'],['SFT参数矩阵','A89:J97','factorial-contrasts.png'],['逐条对照','O4:Q8','factorial-translations.png']]){
    const blob=await wb.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(folder,file),new Uint8Array(await blob.arrayBuffer()));
  }
  const stamp=new Date().toISOString().replaceAll(':','-').replaceAll('.','-'),temp=path.join(folder,'.factorial-formatting.xlsx');await(await SpreadsheetFile.exportXlsx(wb)).save(temp);
  if(hash(await fs.readFile(target))!==oldHash)throw new Error('Workbook changed during repair');
  await fs.writeFile(path.join(folder,'.backups',`${stamp}.xlsx.bak`),oldBytes);await fs.rename(temp,target);
  const record={utc:new Date().toISOString(),prior_sha256:oldHash,current_sha256:hash(await fs.readFile(target)),all_values_formulas_and_chart_bindings_unchanged:true,changed:'Explicit styles on new review column Q, matrix row8 and new contrast header; range.copyFrom did not retain imported formatting'};await fs.writeFile(path.join(folder,`factorial-format-${stamp}.json`),JSON.stringify(record,null,2)+'\n');console.log(JSON.stringify(record));process.exit(0);
}
if(process.argv.includes('--append-factorial')){
  const dir=path.join(root,'reports/sft-factorial-20260922');
  const manifest=await read(path.join(dir,'factorial-manifest.json'));
  for(const f of manifest.files)if(hash(await fs.readFile(path.join(dir,f.path)))!==f.sha256)throw new Error('Factorial input changed');
  const summary=await read(path.join(dir,'factorial-summary.json'));
  const rows=await read(path.join(dir,'factorial-comparison.local.json'));
  const logs=(await read(path.join(dir,'factorial-training-steps.json'))).rank16_lr5e6;
  const review=wb.worksheets.getItem('逐条对照'),matrix=wb.worksheets.getItem('SFT参数矩阵'),detail=wb.worksheets.getItem('SFT参数训练明细');
  const fingerprint=s=>JSON.stringify({values:s.getUsedRange(true).values,formulas:s.getUsedRange(true).formulas,charts:s.charts.items.map(c=>[c.type,c.title.text,c.series.items.map(x=>[x.formula,x.categoryFormula])])});
  const untouched=new Map(wb.worksheets.items.filter(s=>!['逐条对照','SFT参数矩阵','SFT参数训练明细'].includes(s.name)).map(s=>[s.name,fingerprint(s)]));
  const reviewBefore=JSON.stringify([review.getRange('A4:P204').values,review.getRange('A4:P204').formulas]);
  const detailBefore=JSON.stringify([detail.getRange('A4:J3022').values,detail.getRange('A4:J3022').formulas]);
  const ids=review.getRange('K5:K204').values.map(r=>r[0]),lookup=new Map(rows.map(r=>[r.segment_id,r]));
  if(logs.length!==1006||lookup.size!==200||ids.some(id=>!lookup.has(id)))throw new Error('Incomplete matched records');
  for(const [s,address]of [[review,'Q4:Q204'],[matrix,'A8:N8'],[detail,'A3023:J4028']])if(s.getRange(address).values.flat().some(x=>x!==null&&x!==''))throw new Error('Append destination occupied: '+address);
  review.getRange('Q4:Q204').copyFrom(review.getRange('P4:P204'),'all');
  review.getRange('Q4').values=[['SFT rank16＋lr5e-6（1轮）']];
  review.getRange('Q5:Q204').values=ids.map(id=>[lookup.get(id).rank16_lr5e6]);
  review.getRange('Q:Q').format.columnWidth=38;
  const table=review.tables.items.find(t=>t.name==='TranslationReview');const tableStyle=table.style;table.delete();
  const expanded=review.tables.add('A4:Q204',true,'TranslationReview');expanded.style=tableStyle;expanded.showFilterButton=true;
  const r=summary.results.rank16_lr5e6;
  matrix.getRange('A8:N8').copyFrom(matrix.getRange('A7:N7'),'all');
  matrix.getRange('A8:N8').values=[['rank16＋lr5e-6',16,r.learning_rate,null,r.endpoint_valid_loss,summary.aggregate_metrics.COMET.rank16_lr5e6,summary.aggregate_metrics.BLEU.rank16_lr5e6,summary.aggregate_metrics.chrF.rank16_lr5e6,r.format_risk_records,null,null,r.trainable_parameters,'本次追加；同期准备MetricX',r.selected_adapter]];
  const added=logs.map(r=>['rank16＋lr5e-6',r.step,r.loss,r.supervised_tokens,r.seconds,r.gradient_norm_before_clip,r.peak_metal_gb,r.active_metal_gb,null,r.segment_id]);
  detail.tables.items.find(t=>t.name==='SftAblationSteps').rows.add(null,added);
  detail.getRange('A3023:J4028').format.font={name:'Helvetica Neue',size:11,color:'#293647'};
  detail.getRange('C3023:C4028').setNumberFormat('0.0000');detail.getRange('E3023:I4028').setNumberFormat('0.0000');
  detail.getRange('I3023:I4028').formulas=logs.map((_,i)=>[`=C${i+3023}*D${i+3023}`]);
  matrix.getRange('D8').formulas=[["=SUM('SFT参数训练明细'!I3023:I4028)/SUM('SFT参数训练明细'!D3023:D4028)"]];
  matrix.getRange('J8:K8').formulas=[["=SUM('SFT参数训练明细'!E3023:E4028)","=MAX('SFT参数训练明细'!G3023:G4028)"]];
  matrix.getRange('T4:T10').copyFrom(matrix.getRange('S4:S10'),'all');matrix.getRange('T4').values=[['rank16＋lr5e-6']];
  matrix.getRange('T5:T10').values=summary.loss_curves.rank16_lr5e6.map(r=>[r.loss]);
  matrix.getRange('U8:V8').formulas=[['=A8','=F8']];
  const windows=Array.from({length:11},(_,i)=>({start:i*100+3023,end:Math.min((i+1)*100+3022,4028)}));
  for(const [out,prior,formula]of [['P','O',(s,e)=>`SUM(I${s}:I${e})/SUM(D${s}:D${e})`],['U','T',(s,e)=>`AVERAGE(E${s}:E${e})`],['Z','Y',(s,e)=>`AVERAGE(F${s}:F${e})`],['AE','AD',(s,e)=>`MAX(G${s}:G${e})`]]){
    detail.getRange(`${out}4:${out}15`).copyFrom(detail.getRange(`${prior}4:${prior}15`),'all');detail.getRange(`${out}4`).values=[['rank16＋lr5e-6']];detail.getRange(`${out}5:${out}15`).formulas=windows.map(w=>[`=${formula(w.start,w.end)}`]);
  }
  const charts=matrix.charts.items;
  if(charts.length!==6)throw new Error('Unexpected parameter chart layout');
  const bindings=[matrix.getRange('U4:V8'),matrix.getRange('P4:T10'),detail.getRange('L4:P15'),detail.getRange('Q4:U15'),detail.getRange('V4:Z15'),detail.getRange('AA4:AE15')];
  charts.forEach((c,i)=>c.setData(bindings[i]));
  matrix.getRange('A89').values=[['第四格：看到前三组结果后追加，属于单种子开发集探索；相同数据／步数，不代表相同计算量或能耗。']];
  matrix.getRange('A91:J91').copyFrom(matrix.getRange('A13:J13'),'all');
  const contrastNames={lower_lr_at_rank16:'rank16下降低学习率',higher_rank_at_lower_lr:'低学习率下增大rank',new_cell_minus_original:'第四格 − 原配置',rank_by_lr_interaction:'rank×学习率交互差'};
  for(const [i,key]of Object.keys(contrastNames).entries()){
    const c=summary.contrasts[key],n=i+92;matrix.getRange(`A${n}:J${n}`).values=[[contrastNames[key],c.COMET.delta,...c.COMET.paired_group_bootstrap_95_percent,c.BLEU.delta,...c.BLEU.paired_group_bootstrap_95_percent,c.chrF.delta,...c.chrF.paired_group_bootstrap_95_percent]];
  }
  matrix.getRange('A92:A95').format.wrapText=true;matrix.getRange('A92:J95').format.rowHeight=42;matrix.getRange('B92:D95').setNumberFormat('0.0000');matrix.getRange('E92:J95').setNumberFormat('0.00');
  matrix.getRange('A97').values=[['新增来源：sft-factorial-20260922/factorial-summary.json。所有区间用相同21个分组配对重采样2,000次。']];
  if(reviewBefore!==JSON.stringify([review.getRange('A4:P204').values,review.getRange('A4:P204').formulas]))throw new Error('Existing review values, formulas or notes changed');
  if(detailBefore!==JSON.stringify([detail.getRange('A4:J3022').values,detail.getRange('A4:J3022').formulas]))throw new Error('Existing training rows changed');
  for(const [name,before]of untouched)if(before!==fingerprint(wb.worksheets.getItem(name)))throw new Error('Unrelated sheet changed: '+name);
  const computed=matrix.getRange('D8:K8').values[0];if(Math.abs(computed[0]-r.training_token_weighted_loss)>1e-8||Math.abs(computed[6]-r.training_update_seconds)>1e-6)throw new Error('Added training formulas differ from recorded totals');
  console.log((await wb.inspect({kind:'table',range:'SFT参数矩阵!A4:M8',include:'values,formulas',tableMaxRows:5,tableMaxCols:13,maxChars:4000})).ndjson);
  console.log((await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20},maxChars:1000})).ndjson);
  for(const [range,file]of [['A1:N21','factorial-matrix.png'],['A23:N39','factorial-charts.png'],['A42:N79','factorial-training-charts.png'],['A89:J97','factorial-contrasts.png']]){
    const blob=await wb.render({sheetName:'SFT参数矩阵',range,scale:1,format:'png'});await fs.writeFile(path.join(folder,file),new Uint8Array(await blob.arrayBuffer()));
  }
  const preview=await wb.render({sheetName:'逐条对照',range:'O4:Q8',scale:1,format:'png'});await fs.writeFile(path.join(folder,'factorial-translations.png'),new Uint8Array(await preview.arrayBuffer()));
  const stamp=new Date().toISOString().replaceAll(':','-').replaceAll('.','-');const temp=path.join(folder,'.factorial-updating.xlsx');await(await SpreadsheetFile.exportXlsx(wb)).save(temp);
  if(hash(await fs.readFile(target))!==oldHash)throw new Error('Workbook changed during update; reload latest user notes');
  await fs.mkdir(path.join(folder,'.backups'),{recursive:true});await fs.writeFile(path.join(folder,'.backups',`${stamp}.xlsx.bak`),oldBytes);await fs.rename(temp,target);
  const record={updated_utc:new Date().toISOString(),prior_workbook_sha256:oldHash,current_workbook_sha256:hash(await fs.readFile(target)),new_translations:200,new_training_rows:1006,new_sheets:0,updated_charts:6,existing_review_columns_unchanged:true,existing_training_rows_unchanged:true,unrelated_sheets_unchanged:[...untouched.keys()]};await fs.writeFile(path.join(folder,`factorial-update-${stamp}.json`),JSON.stringify(record,null,2)+'\n');console.log(JSON.stringify(record));process.exit(0);
}
if(process.argv.includes('--inspect-only')){
  console.log((await wb.inspect({kind:'table',range:'逐条对照!J4:N7',include:'values,formulas',tableMaxRows:4,tableMaxCols:5,maxChars:2500})).ndjson);
  const preview=await wb.render({sheetName:'逐条对照',range:'A1:F7',scale:1,format:'png'});
  await fs.writeFile(path.join(folder,'ablation-before-review.png'),new Uint8Array(await preview.arrayBuffer()));
  console.log(wb.help('table.resize',{include:'index,examples,notes',maxChars:2000}).ndjson);
  process.exit(0);
}
const summary=await read(path.join(report,'summary.json'));
const comparison=await read(path.join(report,'comparison.local.json'));
const steps=await read(path.join(report,'training_steps.json'));
const manifest=await read(path.join(report,'analysis-manifest.json'));
for(const item of manifest.files){
  if(hash(await fs.readFile(path.join(report,item.path)))!==item.sha256)throw new Error('Analysis file changed: '+item.path);
}
if(summary.records!==200||comparison.length!==200)throw new Error('Unexpected validation size');
const oldSheets=wb.worksheets.items.map(s=>s.name);
if(oldSheets.includes('SFT参数矩阵')||oldSheets.includes('SFT参数训练明细'))throw new Error('Ablation sheets already exist; use an explicit incremental edit');
const fingerprint=s=>JSON.stringify({values:s.getUsedRange(true).values,formulas:s.getUsedRange(true).formulas,charts:s.charts.items.map(c=>({type:c.type,title:c.title.text,series:c.series.items.map(x=>[x.formula,x.categoryFormula])}))});
const untouched=new Map(oldSheets.filter(n=>n!=='逐条对照').map(n=>[n,fingerprint(wb.worksheets.getItem(n))]));
const review=wb.worksheets.getItem('逐条对照');
const beforeValues=review.getRange('A4:N204').values;
const beforeFormulas=review.getRange('A4:N204').formulas;
if(beforeValues[0][9]!=='我的评价'||beforeValues[0][10]!=='条目ID')throw new Error('Review layout changed');
if(review.getRange('O4:P204').values.flat().some(v=>v!==null&&v!==''))throw new Error('Destination review columns occupied');
const byId=new Map(comparison.map(r=>[r.segment_id,r]));
if(byId.size!==200||beforeValues.slice(1).some(r=>!byId.has(r[10])))throw new Error('Review identities differ');
const notes=new Map(beforeValues.slice(1).map(r=>[r[10],r[9]??null]));
const font='Helvetica Neue',blue='#2D5278';
const header={fill:blue,font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:44};
review.getRange('O4:P4').values=[['SFT rank16（1轮）','SFT lr5e-6（rank8／1轮）']];
review.getRange('O5:P204').values=beforeValues.slice(1).map(r=>{const row=byId.get(r[10]);return [row.rank16,row.lr5e6];});
review.getRange('O4:P4').format=header;
review.getRange('O5:P204').format={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
review.getRange('O:P').format.columnWidth=38;
const table=review.tables.items.find(t=>t.name==='TranslationReview');
if(!table)throw new Error('Original review table missing');
// The documented API lacks table resize. Rebind only the expanded review
// table, whose saved source has no active filter criteria, preserving style.
const reviewStyle=table.style;
table.delete();
const expanded=review.tables.add('A4:P204',true,'TranslationReview');
expanded.style=reviewStyle;expanded.showFilterButton=true;
review.getRange('A2').values=[['200条验证文本；J列“我的评价”保持原位。右侧O／P列新增rank16与较低学习率译文。']];
function wrappedLines(text){return String(text??'').split('\n').reduce((n,line)=>n+Math.max(1,Math.ceil([...line].reduce((s,ch)=>s+(ch.codePointAt(0)>255?14:7),0)/(38*7))),0);}
for(let i=0;i<200;i++){
  const area=review.getRange(`O${i+5}:P${i+5}`),values=area.values[0];
  area.format.rowHeight=Math.max(area.format.rowHeight??0,Math.min(405,Math.max(...values.map(wrappedLines))*16+24));
}
if(JSON.stringify(beforeValues)!==JSON.stringify(review.getRange('A4:N204').values)||JSON.stringify(beforeFormulas)!==JSON.stringify(review.getRange('A4:N204').formulas))throw new Error('Original review data or annotations changed');
const names={reference:'原配置',rank16:'rank16',lr5e6:'lr5e-6'};
const arms=['reference','rank16','lr5e6'];
const matrix=wb.worksheets.add('SFT参数矩阵');
matrix.showGridLines=false;
matrix.getRange('A1:N103').format.font={name:font,size:11,color:'#293647'};
matrix.getRange('A1:N103').format.rowHeight=25;
matrix.getRange('A:N').format.columnWidth=16;
matrix.getRange('A:A').format.columnWidth=23;
matrix.getRange('M:N').format.columnWidth=25;
matrix.getRange('A1').values=[['SFT 参数对照']];matrix.getRange('A1').format.font={name:font,size:17,bold:true};matrix.getRange('A1').format.rowHeight=30;
matrix.getRange('A2').values=[['相同基座、真实语料与顺序；各1,006次更新、39,688个监督token，以第1,006步比较200条验证译文。']];
matrix.getRange('A4:N4').values=[['系统','rank','学习率','训练loss','验证loss','COMET','BLEU','chrF','格式风险条数','更新耗时（秒）','Metal峰值（GB）','可训练参数','执行方式','checkpoint']];
matrix.getRange('A4:N4').format=header;
matrix.getRange('A5:N7').values=arms.map(a=>{const r=summary.results[a];return [names[a],r.rank,r.learning_rate,r.training_token_weighted_loss,r.endpoint_valid_loss,summary.aggregate_metrics.COMET[a],summary.aggregate_metrics.BLEU[a],summary.aggregate_metrics.chrF[a],r.format_risk_records,null,null,r.trainable_parameters,a==='reference'?'历史串行':'本次双任务并发',r.selected_adapter];});
matrix.getRange('A5:N7').format.wrapText=true;matrix.getRange('A5:N7').format.verticalAlignment='top';matrix.getRange('A5:N7').format.rowHeight=75;
matrix.getRange('C5:C7').setNumberFormat('0.0E+00');matrix.getRange('D5:F7').setNumberFormat('0.0000');matrix.getRange('G5:H7').setNumberFormat('0.00');matrix.getRange('J5:K7').setNumberFormat('0.00');matrix.getRange('L5:L7').setNumberFormat('#,##0');
matrix.getRange('A9').values=[['计时包含GPU资源竞争，不能用来判断配置本身更快；Metal峰值是进程记录，不是整机内存或能耗。']];
matrix.getRange('A11').values=[['相对原配置的配对差值及95%区间']];matrix.getRange('A11').format.font={name:font,size:14,bold:true};matrix.getRange('A11').format.rowHeight=28;
matrix.getRange('A13:J13').values=[['对照','COMET差','区间下界','区间上界','BLEU差','区间下界','区间上界','chrF差','区间下界','区间上界']];matrix.getRange('A13:J13').format=header;
for(const [i,arm]of ['rank16','lr5e6'].entries()){
  const contrast=summary.contrasts[`${arm}_minus_reference`],row=14+i;
  matrix.getRange(`A${row}:J${row}`).values=[[`${names[arm]} − 原配置`,null,...contrast.COMET.paired_group_bootstrap_95_percent,null,...contrast.BLEU.paired_group_bootstrap_95_percent,null,...contrast.chrF.paired_group_bootstrap_95_percent]];
  for(const [out,col]of [['B','F'],['E','G'],['H','H']])matrix.getRange(`${out}${row}`).formulas=[[`=${col}${i+6}-${col}5`]];
}
matrix.getRange('B14:D15').setNumberFormat('0.0000');matrix.getRange('E14:J15').setNumberFormat('0.00');
matrix.getRange('A17').values=[['按21个分组配对重采样2,000次；单种子开发集探索，区间未做多重比较校正，分数升降不是人工胜率。']];
matrix.getRange('A19').values=[['来源：sft-ablation-2026-09-22/summary.json；逐条译文见“逐条对照”O／P列，J列可继续评价。']];
matrix.getRange('A21').values=[['DeepSeek与原版分数沿用相同200条的既有输出；最终test／challenge未参与。所有参考问题保留在主统计内。']];

const detail=wb.worksheets.add('SFT参数训练明细');detail.showGridLines=false;detail.freezePanes.freezeRows(4);
detail.getRange('A1:J3022').format.font={name:font,size:11,color:'#293647'};
detail.getRange('A:J').format.columnWidth=18;detail.getRange('J:J').format.columnWidth=32;
detail.getRange('A1').values=[['SFT 参数实验训练记录']];detail.getRange('A1').format.font={name:font,size:17,bold:true};detail.getRange('A1').format.rowHeight=30;
detail.getRange('A2').values=[['每次参数更新一行；原配置使用原始串行日志，新增两组在同一GPU并发，按100步窗口绘图。']];
detail.getRange('A4:J4').values=[['系统','更新步数','训练loss','监督token数','更新耗时（秒）','裁剪前梯度范数','累计Metal峰值（GB）','活动Metal（GB）','loss × 监督token数','条目ID']];detail.getRange('A4:J4').format=header;
const all=arms.flatMap(a=>steps[a].map(r=>[names[a],r.step,r.loss,r.supervised_tokens,r.seconds,r.gradient_norm_before_clip,r.peak_metal_gb,r.active_metal_gb,null,r.segment_id]));
if(all.length!==3018)throw new Error('Incomplete step logs');
detail.getRange('A5:J3022').values=all;detail.getRange('I5:I3022').formulas=all.map((_,i)=>[`=C${i+5}*D${i+5}`]);
detail.getRange('C5:C3022').setNumberFormat('0.0000');detail.getRange('E5:I3022').setNumberFormat('0.0000');
detail.tables.add('A4:J3022',true,'SftAblationSteps');
for(let i=0;i<3;i++){
  const first=i*1006+5,last=first+1005;
  matrix.getRange(`J${i+5}:K${i+5}`).formulas=[[`=SUM('SFT参数训练明细'!E${first}:E${last})`,`=MAX('SFT参数训练明细'!G${first}:G${last})`]];
  matrix.getRange(`D${i+5}`).formulas=[[`=SUM('SFT参数训练明细'!I${first}:I${last})/SUM('SFT参数训练明细'!D${first}:D${last})`]];
}
const windows=Array.from({length:11},(_,i)=>({start:i*100+1,end:Math.min((i+1)*100,1006)}));
const chartData=[];
for(const [title,first,last,valueCol,formula,position,format]of [
  ['训练loss（100步加权）','L','O','I',(s,e)=>`SUM(I${s}:I${e})/SUM(D${s}:D${e})`,['A42','G59'],'0.00'],
  ['更新耗时（秒／步，100步平均）','Q','T','E',(s,e)=>`AVERAGE(E${s}:E${e})`,['H42','N59'],'0.00'],
  ['裁剪前梯度范数（100步平均）','V','Y','F',(s,e)=>`AVERAGE(F${s}:F${e})`,['A62','G79'],'0.0'],
  ['累计Metal峰值（GB）','AA','AD','G',(s,e)=>`MAX(G${s}:G${e})`,['H62','N79'],'0.00']]){
  const startColumn=first;
  const index=s=>[...s].reduce((a,c)=>a*26+c.charCodeAt(0)-64,0);
  const letter=n=>{let s='';while(n){n--;s=String.fromCharCode(65+n%26)+s;n=Math.floor(n/26);}return s;};
  detail.getRange(`${first}4:${last}4`).values=[['更新步数',...arms.map(a=>names[a])]];
  detail.getRange(`${first}5:${first}15`).values=windows.map(w=>[w.end]);
  for(let i=0;i<3;i++){
    const col=letter(index(startColumn)+i+1);
    detail.getRange(`${col}5:${col}15`).formulas=windows.map(w=>[`=${formula(i*1006+w.start+4,i*1006+w.end+4)}`]);
  }
  chartData.push({type:'scatter',title,source:detail.getRange(`${first}4:${last}15`),position,format});
}
// Keep exact step labels; exported line charts explicitly use equal spacing.
matrix.getRange('P4:S4').values=[['更新步数',...arms.map(a=>names[a])]];
matrix.getRange('P5:S10').values=summary.loss_curves.reference.map((r,i)=>[r.step,...arms.map(a=>{
  if(summary.loss_curves[a][i].step!==r.step)throw new Error('Validation schedules differ');return summary.loss_curves[a][i].loss;
})]);
chartData.unshift({type:'scatter',title:'验证loss',source:matrix.getRange('P4:S10'),position:['H23','N39'],format:'0.00'});
matrix.getRange('U4:V4').values=[['系统','COMET']];matrix.getRange('U5:V7').formulas=arms.map((_,i)=>[`=A${i+5}`,`=F${i+5}`]);
chartData.unshift({type:'line',title:'COMET（纵轴局部放大）',source:matrix.getRange('U4:V7'),position:['A23','G39'],format:'0.000'});
for(const item of chartData)addChart(matrix,item);
matrix.getRange('A82').values=[['训练loss按监督token加权；每100步汇总一次，最后6步单列。曲线横轴为实际更新步数。']];
matrix.getRange('A84').values=[['配置：最后16层、直接scale20、batch1、Adam、clip1、同一seed42；每组从相同原版基座初始化。']];
matrix.getRange('A86').values=[['BLEU、chrF与逐条COMET差值均保留；最终质量结论还需独立测试与人工评价。']];
for(const [name,value]of untouched)if(fingerprint(wb.worksheets.getItem(name))!==value)throw new Error('Unrelated worksheet changed: '+name);
const afterNotes=new Map(review.getRange('A5:N204').values.map(r=>[r[10],r[9]??null]));
if([...notes].some(([k,v])=>afterNotes.get(k)!==v))throw new Error('Reviewer note changed');
console.log((await wb.inspect({kind:'table',range:'SFT参数矩阵!A4:M7',include:'values,formulas',tableMaxRows:4,tableMaxCols:13,maxChars:4000})).ndjson);
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20},maxChars:1500});console.log(errors.ndjson);
for(const [sheetName,range,file]of [['SFT参数矩阵','A1:N21','ablation-matrix.png'],['SFT参数矩阵','A23:N39','ablation-charts.png'],['SFT参数矩阵','A42:N79','ablation-training-charts.png'],['SFT参数训练明细','A1:J9','ablation-trace.png'],['逐条对照','N4:P9','ablation-translations.png']]){
  const blob=await wb.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(folder,file),new Uint8Array(await blob.arrayBuffer()));
}
const stamp=new Date().toISOString().replaceAll(':','-').replaceAll('.','-');
const temp=path.join(folder,'.ablation-updating.xlsx');const exported=await SpreadsheetFile.exportXlsx(wb);await exported.save(temp);
if(hash(await fs.readFile(target))!==oldHash)throw new Error('Workbook changed during update; preserve user edits and retry from latest bytes');
await fs.mkdir(path.join(folder,'.backups'),{recursive:true});await fs.writeFile(path.join(folder,'.backups',`${stamp}.xlsx.bak`),oldBytes);await fs.rename(temp,target);
const record={updated_utc:new Date().toISOString(),report_sha256:hash(await fs.readFile(path.join(report,'summary.json'))),prior_workbook_sha256:oldHash,current_workbook_sha256:hash(await fs.readFile(target)),rows:200,new_translations:400,new_training_logs:2012,reviewer_notes_preserved:notes.size,nonempty_reviewer_notes:[...notes.values()].filter(x=>x!==null&&x!=='').length,old_review_columns_unchanged:true,unrelated_sheets_unchanged:[...untouched.keys()],new_sheets:['SFT参数矩阵','SFT参数训练明细'],new_native_charts:6};
await fs.writeFile(path.join(folder,`ablation-update-${stamp}.json`),JSON.stringify(record,null,2)+'\n');console.log(JSON.stringify(record));
