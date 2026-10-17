import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {Workbook,SpreadsheetFile,FileBlob} from '@oai/artifact-tool';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const folder=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const target=path.join(folder,'实验记录与译文评价.xlsx');
const run=path.join(root,process.argv[2]??'runs/2026-09-22_sft_epochs_01');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const oldBytes=await fs.readFile(target),oldHash=digest(oldBytes);
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(target));
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const jsonl=async p=>{try{return (await fs.readFile(p,'utf8')).trim().split('\n').filter(Boolean).map(JSON.parse);}catch(e){if(e.code==='ENOENT')return [];throw e;}};
const original=await read(path.join(root,'reports/validation-2026-09-22-v2/summary.json'));
const originalSft=await read(path.join(root,'runs/2026-09-22_sft_01/outputs/result.json'));
const oldSteps=await jsonl(path.join(root,'runs/2026-09-22_sft_01/logs/train_steps.jsonl'));
const epochResults=await jsonl(path.join(run,'outputs/epoch_results.jsonl'));
const manifest=await read(path.join(run,'run-manifest.json'));
const baseline={epoch:1,step:1006,valid_loss:originalSft.selected_valid_loss,
  ...Object.fromEntries(['COMET','BLEU','chrF'].map(k=>[k,original.metrics[k].sft])),
  training_token_weighted_loss:oldSteps.reduce((s,r)=>s+r.loss*r.supervised_tokens,0)/oldSteps.reduce((s,r)=>s+r.supervised_tokens,0),
  epoch_training_seconds:oldSteps.reduce((s,r)=>s+r.seconds,0),
  peak_metal_gb:originalSft.peak_metal_gb,adapter:originalSft.selected_adapter};
const results=new Map([[1,baseline],...epochResults.map(r=>[r.epoch,r])]);
const readonly=['评测汇总','训练曲线','训练明细','评测明细','实验矩阵','记录与来源'];
const fingerprints=Object.fromEntries(readonly.map(name=>{const s=wb.worksheets.getItem(name);return [name,JSON.stringify({values:s.getUsedRange(true).values,formulas:s.getUsedRange(true).formulas,charts:s.charts.items.map(c=>({type:c.type,title:c.title.text,series:c.series.items.map(x=>[x.formula,x.categoryFormula])}))})];}));
const review=wb.worksheets.getItem('逐条对照');
let headers=review.getRange('A4:N4').values[0];
let idIndex=headers.indexOf('条目ID'),noteIndex=headers.indexOf('我的评价');
if(idIndex<0||noteIndex<0)throw new Error('Review identity or annotation column missing');
const priorRows=review.getRange(`A5:N204`).values;
const notes=new Map(priorRows.map(r=>[r[idIndex],r[noteIndex]??null]));
if(notes.size!==200)throw new Error('Duplicate or missing review identities');
if(!headers.includes('B2 SFT（2轮）')){
  if(idIndex!==7||noteIndex!==6||headers.slice(11).some(x=>x!=null&&x!==''))throw new Error('Unrecognized edited layout; preserve user workbook and inspect first');
  const metadataSnapshot=review.getRange('G4:K204').values.map(r=>[...r]);
  review.tables.items.find(t=>t.name==='TranslationReview').delete();
  review.getRange('J4:N204').copyFrom(review.getRange('G4:K204'),'all');
  // copyFrom can visit overlapping cells in-place; restore the value snapshot.
  review.getRange('J4:N204').values=metadataSnapshot;
  review.getRange('G4:I204').clear({applyTo:'all'});
  review.getRange('G4:I4').values=[['B2 SFT（2轮）','B3 SFT（3轮）','B4 SFT（4轮）']];
  review.getRange('G5:I204').format={font:{name:'Helvetica Neue',size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
  for(const [col,width]of Object.entries({G:38,H:38,I:38,J:48,K:31,L:40,M:24,N:15}))review.getRange(`${col}:${col}`).format.columnWidth=width;
  review.getRange('E4').values=[['B SFT（1轮）']];
  const table=review.tables.add('A4:N204',true,'TranslationReview');table.showFilterButton=true;
  review.getRange('G4:I4').format={fill:'#2D5278',font:{name:'Helvetica Neue',size:11,bold:true,color:'#FFFFFF'},wrapText:true};
  review.getRange('J4').format.fill='#805A21';review.getRange('J5:J204').format.fill='#FFF1CE';
  review.getRange('A2').values=[['验证集 200 条；黄色“我的评价”可填写并保存。B2 / B3 / B4 空白表示尚未完成。']];
}
headers=review.getRange('A4:N4').values[0];idIndex=headers.indexOf('条目ID');noteIndex=headers.indexOf('我的评价');
if(headers[12]==='我的评价'&&headers[13]==='条目ID'){
  // Repair the first undelivered migration's overlap artifact only; annotations
  // and IDs in J/K were intact. Reconcile immutable metadata against the source.
  const canonical=await read(path.join(root,'reports/validation-2026-09-22-v2/comparison.local.json'));
  const byId=new Map(canonical.map(r=>[r.segment_id,r]));
  review.getRange('M4:N4').values=[['文本类型','预选100条']];
  review.getRange('M5:N204').values=review.getRange('K5:K204').values.map(([id])=>[byId.get(id).module,byId.get(id).random_review_sample?'是':'否']);
}
if(process.argv.includes('--repair-review-table')){
  const old=review.tables.items.find(t=>t.name==='TranslationReview');const style=old.style;old.delete();
  const fixed=review.tables.add('A4:N204',true,'TranslationReview');fixed.style=style;fixed.showFilterButton=true;
}
const currentRows=review.getRange('A5:N204').values;
for(const epoch of [2,3,4]){
  if(!results.has(epoch))continue;
  const translations=await jsonl(path.join(run,`outputs/epoch_${String(epoch).padStart(2,'0')}_translations.local.jsonl`));
  const byId=new Map(translations.map(r=>[r.segment_id,r.raw_text]));
  if(byId.size!==200||currentRows.some(r=>!byId.has(r[idIndex])))throw new Error('Incomplete or mismatched epoch translations');
  const col=['G','H','I'][epoch-2];review.getRange(`${col}5:${col}204`).values=currentRows.map(r=>[byId.get(r[idIndex])]);
}
for(const r of review.getRange('A5:N204').values)if((r[noteIndex]??null)!==notes.get(r[idIndex]))throw new Error('Reviewer note changed');
function wrappedLines(text,width){return String(text??'').split('\n').reduce((count,line)=>count+Math.max(1,Math.ceil([...line].reduce((s,ch)=>s+(ch.codePointAt(0)>255?14:7),0)/(width*7))),0);}
for(const [index,row]of review.getRange('A5:N204').values.entries()){
  const required=Math.max(wrappedLines(row[1],48),...row.slice(2,9).map(value=>wrappedLines(value,38)),wrappedLines(row[noteIndex],48));
  const range=review.getRange(`A${index+5}:N${index+5}`);
  range.format.rowHeight=Math.max(range.format.rowHeight??0,Math.min(405,Math.max(60,required*16+24)));
}
review.getRange('G4:I4').format.verticalAlignment='center';
review.freezePanes.freezeRows(4);review.freezePanes.freezeColumns(3);

let sheet;try{sheet=wb.worksheets.getItem('纯SFT轮数矩阵');}catch{sheet=wb.worksheets.add('纯SFT轮数矩阵');}
const font='Helvetica Neue',blue='#2D5278';
const newSheet=sheet.getUsedRange(true).values.flat().filter(x=>x!==null).length===0;
if(newSheet){
  sheet.showGridLines=false;sheet.getRange('A1:M54').format.font={name:font,size:11,color:'#293647'};
  sheet.getRange('A1:M54').format.rowHeight=25;
  sheet.getRange('A1:M54').format.verticalAlignment='top';
  for(const [col,width]of Object.entries({A:13,B:12,C:18,D:16,E:15,F:15,G:15,H:22,I:21,J:17,K:31,L:24,M:40}))sheet.getRange(`${col}:${col}`).format.columnWidth=width;
  sheet.getRange('A1').values=[['纯 SFT 训练轮数对照']];sheet.getRange('A1').format.font={name:font,size:17,bold:true};sheet.getRange('A1').format.rowHeight=30;
  sheet.getRange('A2').values=[['同一批 1,006 条真实训练数据，比较完整训练 1 / 2 / 3 / 4 遍；不加入 GRPO。']];sheet.getRange('A2').format.font.color='#617284';
  sheet.getRange('A4:M4').values=[['实验ID','epoch数','累计更新步数','验证loss','COMET','BLEU','chrF','本轮更新耗时（秒）','累计更新耗时（秒）','峰值Metal（GB）','执行状态','训练设置','checkpoint']];
  sheet.getRange('A4:M4').format={fill:blue,font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,rowHeight:45};
  sheet.getRange('A5:M8').format.wrapText=true;sheet.getRange('A5:M8').format.rowHeight=70;
  sheet.getRange('D5:E8').setNumberFormat('0.0000');sheet.getRange('F5:J8').setNumberFormat('0.00');
  sheet.getRange('A11').values=[['第 1 轮：沿用已完成的 B。多轮批次重放第 1 轮以恢复 Adam 状态，权重逐项一致后才继续。']];
  sheet.getRange('A13').values=[['各轮用同一验证集及生成参数；按轮末验证 loss 选择 checkpoint，保留所有轮次的好坏结果。']];
  sheet.getRange('A15').values=[['原矩阵 B / C / D / F 保持原定义。此处额外增加 B2 / B3 / B4，不改变 GRPO 的第 1 轮初始化。']];
  sheet.getRange('A17').values=[['最终 test 300 条及 challenge 100 条尚未生成；这里属于验证集开发对照。']];
  sheet.getRange('A19:D19').values=[['epoch数','验证loss','COMET','BLEU']];sheet.getRange('A19:D19').format={fill:blue,font:{name:font,bold:true,color:'#FFFFFF'}};
}
let cumulative=0;
const grid=[];
for(const epoch of [1,2,3,4]){
  const r=results.get(epoch);if(r)cumulative+=r.epoch_training_seconds;
  const state=r?(epoch===1&&!epochResults.some(x=>x.epoch===1)?'原批次已完成':manifest.status==='complete'?'已完成':'结果已生成，整体验证待完成'):
    manifest.status==='failed'?'当前批次已中止，待修复':manifest.status==='running'?'训练计划内，尚无本轮结果':'待执行';
  grid.push([`SFT-${epoch}`,epoch,1006*epoch,r?.valid_loss??null,r?.COMET??null,r?.BLEU??null,r?.chrF??null,r?.epoch_training_seconds??null,r?cumulative:null,r?.peak_metal_gb??null,state,'rank8 / lr1e-5 / batch1',r?.adapter??null]);
}
sheet.getRange('A5:M8').values=grid;
sheet.getRange('A4:M8').format.verticalAlignment='top';
sheet.getRange('J4').values=[['累计Metal峰值（GB）']];
sheet.getRange('N:N').format.columnWidth=22;
sheet.getRange('N4').values=[['本轮训练loss（目标token加权）']];
sheet.getRange('N4').format={fill:blue,font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'top'};
sheet.getRange('N5:N8').values=[1,2,3,4].map(epoch=>[results.get(epoch)?.training_token_weighted_loss??null]);
sheet.getRange('N5:N8').setNumberFormat('0.0000');sheet.getRange('N5:N8').format.verticalAlignment='top';
sheet.getRange('A12').values=[['耗时为本批次实际参数更新耗时；含第 1 轮重放，不含翻译、评分、加载。Metal 不等于整机内存或功耗。']];
for(const epoch of [1,2,3,4])if(results.has(epoch))sheet.getRange(`I${epoch+4}`).formulas=[[`=SUM(H$5:H${epoch+4})`]];
sheet.getRange('A20:D23').values=[1,2,3,4].map(epoch=>[epoch,null,null,null]);
for(const epoch of [1,2,3,4])if(results.has(epoch))sheet.getRange(`B${epoch+19}:D${epoch+19}`).formulas=[[`=D${epoch+4}`,`=E${epoch+4}`,`=F${epoch+4}`]];
sheet.getRange('B20:C23').setNumberFormat('0.0000');sheet.getRange('D20:D23').setNumberFormat('0.00');
const n=results.size;
if(n>=2){
  sheet.getRange('A24').values=[['折线图纵轴自动缩放；微小差值请结合上方分数与后续统计区间解读。']];
  sheet.getRange('E19').values=[['本轮训练loss']];
  for(const epoch of [1,2,3,4])if(results.has(epoch))sheet.getRange(`E${epoch+19}`).formulas=[[`=N${epoch+4}`]];
  const plots=[['验证 loss','B','G','H',['A26','F41'],'0.00'],['COMET','C','J','K',['G26','L41'],'0.0000'],['BLEU','D','M','N',['A44','F59'],'0.0000'],['本轮训练 loss（目标 token 加权）','E','P','Q',['G44','L59'],'0.00']];
  for(let i=0;i<plots.length;i++){
    const [label,column,left,right,position,format]=plots[i];
    sheet.getRange(`${left}19:${right}19`).values=[['epoch数',label]];
    sheet.getRange(`${left}20:${right}${19+n}`).formulas=Array.from({length:n},(_,j)=>[`=A${20+j}`,`=${column}${20+j}`]);
    const data=sheet.getRange(`${left}19:${right}${19+n}`);
    let ch=sheet.charts.items[i];if(ch){ch.setData(data);}else{ch=sheet.charts.add('line',data);ch.setPosition(...position);ch.title=label;ch.titleTextStyle.typeface=font;ch.titleTextStyle.fontSize=14;ch.hasLegend=false;ch.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:11}};}
    ch.yAxis={numberFormatCode:format,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:11}};
  }
}
// The original one-epoch logs remain intact. This separate trace records the
// continuous four-epoch batch, including its independently measured replay cost.
if(manifest.status==='complete'){
  const steps=await jsonl(path.join(run,'logs/train_steps.jsonl'));
  if(steps.length!==4024||steps.some((r,i)=>r.step!==i+1))throw new Error('Incomplete four-epoch training trace');
  let detail;try{detail=wb.worksheets.getItem('多轮SFT训练明细');}catch{detail=wb.worksheets.add('多轮SFT训练明细');}
  detail.showGridLines=false;detail.freezePanes.freezeRows(4);
  detail.getRange('A1:W4030').format.font={name:font,size:11,color:'#293647'};
  detail.getRange('A:K').format.columnWidth=17;detail.getRange('K:K').format.columnWidth=34;
  detail.getRange('A1').values=[['连续四轮 SFT 训练记录']];detail.getRange('A1').format.font={name:font,size:17,bold:true};
  detail.getRange('A1').format.rowHeight=30;detail.getRange('A2').format.rowHeight=24;
  detail.getRange('A2').values=[['每行一次参数更新；本批次第 1 轮为恢复 Adam 状态的重放。右侧每 100 步汇总，不跨 epoch 合并。']];
  detail.getRange('A4:K4').values=[['epoch','累计步数','轮内步数','训练loss','目标token数','更新耗时（秒）','裁剪前梯度范数','累计Metal峰值（GB）','活动Metal（GB）','loss × 目标token数','条目ID']];
  detail.getRange('A4:K4').format={fill:blue,font:{name:font,size:11,bold:true,color:'#FFFFFF'},rowHeight:44,wrapText:true};
  detail.getRange('A5:K4028').values=steps.map(r=>[r.epoch,r.step,r.step_in_epoch,r.loss,r.supervised_tokens,r.seconds,r.gradient_norm_before_clip,r.peak_metal_gb,r.active_metal_gb,null,r.segment_id]);
  detail.getRange('J5:J4028').formulas=steps.map((_,i)=>[`=D${i+5}*E${i+5}`]);
  detail.getRange('D5:D4028').setNumberFormat('0.0000');detail.getRange('F5:J4028').setNumberFormat('0.0000');
  if(!detail.tables.items.some(t=>t.name==='SftEpochSteps'))detail.tables.add('A4:K4028',true,'SftEpochSteps');
  const windows=[];
  for(let epoch=1;epoch<=4;epoch++)for(let first=1;first<=1006;first+=100){
    const last=Math.min(first+99,1006),start=(epoch-1)*1006+first+4,end=(epoch-1)*1006+last+4;
    windows.push({step:(epoch-1)*1006+last,start,end});
  }
  const traces=[
    ['训练 loss（每 100 步加权）','M','N',w=>`=SUM(J${w.start}:J${w.end})/SUM(E${w.start}:E${w.end})`,['A64','F80'],'0.00'],
    ['更新耗时（秒／步，100 步平均）','P','Q',w=>`=AVERAGE(F${w.start}:F${w.end})`,['G64','L80'],'0.00'],
    ['裁剪前梯度范数（100 步平均）','S','T',w=>`=AVERAGE(G${w.start}:G${w.end})`,['A83','F99'],'0.0'],
    ['累计 Metal 峰值（GB）','V','W',w=>`=MAX(H${w.start}:H${w.end})`,['G83','L99'],'0.00']
  ];
  sheet.getRange('A61').values=[['以下按每 100 步汇总，轮末不足 100 步单列；完整 4,024 步见“多轮SFT训练明细”。loss 按目标 token 加权。']];
  for(let index=0;index<traces.length;index++){
    const [label,left,right,formula,position,format]=traces[index];
    detail.getRange(`${left}4:${right}4`).values=[['累计步数',label]];
    detail.getRange(`${left}5:${left}${windows.length+4}`).values=windows.map(w=>[w.step]);
    detail.getRange(`${right}5:${right}${windows.length+4}`).formulas=windows.map(w=>[formula(w)]);
    detail.getRange(`${right}5:${right}${windows.length+4}`).setNumberFormat(format);
    const source=detail.getRange(`${left}4:${right}${windows.length+4}`);
    let ch=sheet.charts.items[index+4];
    if(ch){ch.setData(source);}else{ch=sheet.charts.add('scatter',source);ch.setPosition(...position);ch.title=label;ch.titleTextStyle.typeface=font;ch.titleTextStyle.fontSize=13;ch.hasLegend=false;ch.xAxis={numberFormatCode:'0',numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};ch.xAxis.title.text='累计更新步数';ch.yAxis={numberFormatCode:format,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};}
  }
  const selected=await read(path.join(run,'outputs/result.json'));
  sheet.getRange('A10').values=[[`按轮末验证 loss 选择：第 ${selected.selected_epoch} 轮。所有 4 轮译文均保留，最终 test 尚未生成。`]];
  review.getRange('A2').values=[['验证集 200 条；第 1—4 轮译文已齐。黄色 J 列“我的评价”可填写并保存，按条目 ID 保留。']];
  const analysis=await read(path.join(root,'reports/sft-epochs-2026-09-22/summary.json'));
  if(analysis.sources.run_manifest_sha256!==digest(await fs.readFile(path.join(run,'run-manifest.json'))))throw new Error('Epoch statistics belong to a different run');
  sheet.getRange('A103').values=[['配对差值与 95% 区间']];sheet.getRange('A103').format.font={name:font,size:15,bold:true};
  sheet.getRange('A103').format.rowHeight=28;
  sheet.getRange('A104').values=[['同一 200 条验证文本，按 21 个剧情分组配对重采样 2,000 次；差值为前者减后者。']];
  sheet.getRange('A106:J106').values=[['对照','COMET差','区间下界','区间上界','BLEU差','区间下界','区间上界','chrF差','区间下界','区间上界']];
  sheet.getRange('A106:J106').format={fill:blue,font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,rowHeight:42};
  let contrastRow=107;
  for(const epoch of [2,3,4])for(const ref of ['base','sft_1','deepseek']){
    const contrast=analysis.contrasts[`sft_${epoch}_minus_${ref}`];
    const label={base:'原版',sft_1:'SFT-1',deepseek:'DeepSeek'}[ref];
    const data=[`SFT-${epoch} − ${label}`];
    for(const metric of ['COMET','BLEU','chrF'])data.push(null,...contrast[metric].paired_group_bootstrap_95_percent);
    sheet.getRange(`A${contrastRow}:J${contrastRow}`).values=[data];
    for(const [target,metricColumn,summaryRow]of [['B','E',5],['E','F',6],['H','G',7]]){
      const reference=ref==='sft_1'?`${metricColumn}5`:`'评测汇总'!${ref==='base'?'B':'D'}${summaryRow}`;
      sheet.getRange(`${target}${contrastRow}`).formulas=[[`=${metricColumn}${epoch+4}-${reference}`]];
    }
    contrastRow++;
  }
  sheet.getRange('A107:J115').format={font:{name:font,size:11,color:'#293647'},wrapText:true,rowHeight:42,verticalAlignment:'top'};
  sheet.getRange('B107:D115').setNumberFormat('0.0000');sheet.getRange('E107:J115').setNumberFormat('0.00');
  sheet.getRange('A117').values=[['区间用于探索，未校正多重比较或 checkpoint 选择偏差；分数变化不等于人工胜率。']];
  sheet.getRange('A119').values=[['统计来源：sft-epochs-2026-09-22/summary.json；原始译文与训练记录按批次保留。']];
  const reviews=await read(path.join(folder,'reference-review.local.json'));
  if(reviews.some(r=>r.segment_id==='EK2-50897ede192daaa44d4a')){
    sheet.getRange('A122').values=[['参考核查：样例 016']];sheet.getRange('A122').format.font={name:font,size:15,bold:true};
    sheet.getRange('A122').format.rowHeight=28;
    sheet.getRange('A124').values=[['take on the full might 在此为“承受全部威力”。脚本将本句用于失败通知，随即大幅扣分。']];
    sheet.getRange('A126').values=[['原版／SFT-1 的“施展”译反施受关系；DeepSeek 保留原意。参考“看我挡住！”与当前结果提示不贴合，历史版本待核对。']];
    sheet.getRange('A128').values=[['此例仍保留在原始评测中；未据此改写冻结参考或选择规则。详见 reference-review.local.json。']];
  }
}
const after=Object.fromEntries(readonly.map(name=>{const s=wb.worksheets.getItem(name);return [name,JSON.stringify({values:s.getUsedRange(true).values,formulas:s.getUsedRange(true).formulas,charts:s.charts.items.map(c=>({type:c.type,title:c.title.text,series:c.series.items.map(x=>[x.formula,x.categoryFormula])}))})];}));
for(const name of readonly)if(after[name]!==fingerprints[name])throw new Error('Unrelated worksheet changed: '+name);
const check=await wb.inspect({kind:'table',range:'纯SFT轮数矩阵!A4:L8',include:'values,formulas',tableMaxRows:5,tableMaxCols:12,maxChars:5000});
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20},maxChars:1500});
console.log(check.ndjson);console.log(errors.ndjson);
const previews=[['纯SFT轮数矩阵','A1:L23','epoch-matrix.png'],['逐条对照','E1:N7','review-updated.png']];
if(n>=2)previews.push(['纯SFT轮数矩阵','A25:L59','epoch-charts.png']);
if(manifest.status==='complete')previews.push(['多轮SFT训练明细','A1:K10','epoch-trace.png'],['纯SFT轮数矩阵','A61:L99','epoch-training-charts.png'],['纯SFT轮数矩阵','A103:L128','epoch-intervals.png']);
for(const [name,area,file]of previews){
  const blob=await wb.render({sheetName:name,range:area,scale:1,format:'png'});await fs.writeFile(path.join(folder,file),new Uint8Array(await blob.arrayBuffer()));
}
const stamp=new Date().toISOString().replaceAll(':','-').replaceAll('.','-');
const temp=path.join(folder,'.workbook-updating.xlsx');const output=await SpreadsheetFile.exportXlsx(wb);await output.save(temp);
if(digest(await fs.readFile(target))!==oldHash)throw new Error('Workbook changed during update. Preserve new reviewer edits and retry from the latest file.');
await fs.mkdir(path.join(folder,'.backups'),{recursive:true});await fs.writeFile(path.join(folder,'.backups',`${stamp}.xlsx.bak`),oldBytes);await fs.rename(temp,target);
const record={updated_utc:new Date().toISOString(),source_run:path.relative(root,run),completed_epoch_records:epochResults.length,visible_epoch_results:results.size,reviewer_notes_preserved:notes.size,nonempty_reviewer_notes:[...notes.values()].filter(x=>x!==null&&x!=='').length,unrelated_sheets_unchanged:readonly,prior_workbook_sha256:oldHash,current_workbook_sha256:digest(await fs.readFile(target))};
await fs.writeFile(path.join(folder,`epoch-update-${stamp}.json`),JSON.stringify(record,null,2)+'\n');
console.log(JSON.stringify(record));
