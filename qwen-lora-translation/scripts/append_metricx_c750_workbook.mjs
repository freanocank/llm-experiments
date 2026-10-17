import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {SpreadsheetFile, FileBlob} from '@oai/artifact-tool';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const folder=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const target=path.join(folder,'实验记录与译文评价.xlsx');
const staging=path.join(folder,'.metricx-c750-staging.xlsx');
const receiptPath=path.join(folder,'metricx-c750-update-receipt.json');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=async(p,o)=>fs.writeFile(p,JSON.stringify(o,null,2)+'\n');
if(process.argv.includes('--commit')){
  const r=await read(receiptPath);
  if(r.status!=='STAGED'||digest(await fs.readFile(target))!==r.prior_sha256||digest(await fs.readFile(staging))!==r.staged_sha256)throw new Error('Workbook changed; preserve current annotations and rebuild');
  const check=await read(path.join(folder,'metricx-c750-preservation-check.json'));
  if(check.errors.length||check.new_sha256!==r.staged_sha256||check.old_sha256!==r.prior_sha256)throw new Error('Saved-file preservation check has not passed');
  await fs.mkdir(path.join(folder,'.backups'),{recursive:true});
  r.backup=path.join(folder,'.backups',`metricx-c750-${new Date().toISOString().replaceAll(':','-')}.xlsx.bak`);
  await fs.copyFile(target,r.backup,1);
  await fs.rename(staging,target);
  r.status='COMMITTED';r.committed_utc=new Date().toISOString();r.current_sha256=digest(await fs.readFile(target));
  await write(receiptPath,r);console.log(JSON.stringify(r));process.exit(0);
}
const oldBytes=await fs.readFile(target),oldHash=digest(oldBytes);
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(target));
async function render(sheetName,range,file){
  const b=await wb.render({sheetName,range,scale:1,format:'png'});
  await fs.writeFile(path.join(folder,file),new Uint8Array(await b.arrayBuffer()));
}
if(process.argv.includes('--inspect')){
  for(const range of ['逐条对照!J4:T5','GRPO检查点!A1:J24','GRPO检查点!P104:V110'])console.log((await wb.inspect({kind:'table',range,include:'values,formulas',tableMaxRows:24,tableMaxCols:11,maxChars:7500})).ndjson);
  const matrix=wb.worksheets.getItem('GRPO检查点');
  console.log(JSON.stringify({prior_sha256:oldHash,charts:matrix.charts.items.map(c=>({title:c.title.text,series:c.series.items.map(s=>({formula:s.formula,category:s.categoryFormula}))})),last_detail:wb.worksheets.getItem('GRPO训练明细').getRange('A500:Y504').values}));
  await render('逐条对照','R4:S7','metricx-c750-before-review.png');
  await render('GRPO检查点','A1:J24','metricx-c750-before-matrix.png');
  await render('GRPO检查点','A25:N42','metricx-c750-before-validation.png');
  process.exit(0);
}
const report=path.join(root,'reports/metricx-checkpoint-preview-20260923-c750');
const manifest=await read(path.join(report,'manifest.json'));
for(const f of manifest.files)if(digest(await fs.readFile(path.join(report,f.path)))!==f.sha256)throw new Error('Score artifact changed: '+f.path);
const summary=await read(path.join(report,'summary.json'));
const rows=await read(path.join(report,'comparison.local.json'));
const validation=await read(path.join(report,'validation_snapshot.local.json'));
if(summary.records!==200||rows.length!==200||summary.step!==750||validation.caps!==0)throw new Error('Incomplete C750 validation');
const byId=new Map(rows.map(r=>[r.segment_id,r]));
const rawTrain=(await fs.readFile(path.join(root,'runs/2026-09-22_metricx_grpo_c_01/logs/train_steps.jsonl'),'utf8')).split('\n').slice(0,750);
const logs=rawTrain.map(JSON.parse);
if(logs.length!==750||logs.some((r,i)=>r.step!==i+1))throw new Error('Incomplete first 750 training groups');
const trainSnapshot=path.join(folder,'metricx-c750-training-0750.jsonl');
await fs.writeFile(trainSnapshot,rawTrain.join('\n')+'\n');
const review=wb.worksheets.getItem('逐条对照'),matrix=wb.worksheets.getItem('GRPO检查点'),detail=wb.worksheets.getItem('GRPO训练明细');
const oldReview=JSON.stringify({values:review.getRange('A4:S204').values,formulas:review.getRange('A4:S204').formulas});
const oldDetail=JSON.stringify({values:detail.getRange('A4:Y504').values,formulas:detail.getRange('A4:Y504').formulas});
const oldMatrix=JSON.stringify({values:matrix.getRange('A4:J18').values,formulas:matrix.getRange('A4:J18').formulas});
const reviewRows=review.getRange('A4:S204').values;
if(reviewRows[0][9]!=='我的评价'||reviewRows[0][10]!=='条目ID'||byId.size!==200||reviewRows.slice(1).some(r=>!byId.has(r[10])))throw new Error('Review schema or IDs differ');
if(review.getRange('T4:T204').values.flat().some(v=>v!==null&&v!==''))throw new Error('T append column occupied');
if(matrix.getRange('A10:I10').values.flat().some(v=>v!==null&&v!==''))throw new Error('Summary append row occupied');
if(detail.getRange('A505:Y754').values.flat().some(v=>v!==null&&v!==''))throw new Error('Detail append rows occupied');
const frozenSheets=wb.worksheets.items.filter(s=>!['逐条对照','GRPO检查点','GRPO训练明细'].includes(s.name)).map(s=>s.name);
const fingerprint=name=>{const s=wb.worksheets.getItem(name);return JSON.stringify({values:s.getUsedRange(true).values,formulas:s.getUsedRange(true).formulas,charts:s.charts.items.map(c=>[c.type,c.title.text,c.series.items.map(x=>[x.formula,x.categoryFormula])])});};
const snapshots=new Map(frozenSheets.map(n=>[n,fingerprint(n)]));
for(const p of execFileSync('/usr/bin/unzip',['-Z1',target],{encoding:'utf8'}).split('\n').filter(p=>/^xl\/tables\/.*\.xml$/.test(p))){
  const xml=execFileSync('/usr/bin/unzip',['-p',target,p],{encoding:'utf8'});
  if((xml.includes('name="TranslationReview"')||xml.includes('name="MetricXGRPOPreviewTraining"'))&&xml.includes('<filterColumn'))throw new Error('Active filter needs preservation before resizing');
}
function resizeTable(sheet,name,range){
  const t=sheet.tables.items.find(t=>t.name===name);if(!t)throw new Error('Missing table '+name);
  const settings={style:t.style,showHeaders:t.showHeaders,showTotals:t.showTotals,showBandedColumns:t.showBandedColumns,showFilterButton:t.showFilterButton};
  t.delete();const replacement=sheet.tables.add(range,true,name);for(const [k,v]of Object.entries(settings))if(v!==undefined)replacement[k]=v;
}
review.getRange('T4:T204').copyFrom(review.getRange('S4:S204'),'all');
review.getRange('T4').values=[['C：GRPO第750组（中途）']];
review.getRange('T5:T204').values=reviewRows.slice(1).map(r=>[byId.get(r[10]).candidate]);
review.getRange('T4').format={fill:'#2D5278',font:{name:'Helvetica Neue',size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center'};
review.getRange('T5:T204').format={font:{name:'Helvetica Neue',size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
review.getRange('T:T').format.columnWidth=38;
resizeTable(review,'TranslationReview','A4:T204');
review.getRange('A2').values=[['同一200条验证文本；J列可填写评价。R／S／T列为C组第250／500／750组中途译文，尚未选定最终checkpoint。']];
for(let row=5;row<=204;row++){
  const r=review.getRange(`T${row}`),text=String(r.values[0][0]??'');
  const lines=text.split('\n').reduce((n,line)=>n+Math.max(1,Math.ceil([...line].reduce((sum,c)=>sum+(c.codePointAt(0)>255?14:7),0)/(38*7))),0);
  r.format.rowHeight=Math.max(r.format.rowHeight??0,Math.min(405,lines*16+24));
}
matrix.getRange('A10:I10').copyFrom(matrix.getRange('A8:I8'),'all');
matrix.getRange('A10:I10').values=[['C 第750组',750,logs[749].optimizer_updates,summary.metrics.COMET.candidate,summary.metrics.BLEU.candidate,summary.metrics.chrF.candidate,validation.mean_MetricX,200,'中途预览']];
matrix.getRange('A10:I10').format={font:{name:'Helvetica Neue',size:11,color:'#293647'},wrapText:true,verticalAlignment:'top',rowHeight:38};
matrix.getRange('D10').setNumberFormat('0.00000');matrix.getRange('E10:G10').setNumberFormat('0.000');
matrix.getRange('A24').copyFrom(matrix.getRange('A20'),'all');
matrix.getRange('A24').values=matrix.getRange('A20').values;
for(const [n,b]of [[19,'sft'],[20,'deepseek']]){
  matrix.getRange(`A${n}:J${n}`).copyFrom(matrix.getRange('A18:J18'),'all');
  const c=summary.contrasts[b],other=b==='sft'?6:9;
  matrix.getRange(`A${n}:J${n}`).values=[[`C750 − ${b==='sft'?'B':'DeepSeek'}`,null,...c.COMET.paired_group_bootstrap_95_percent,null,...c.BLEU.paired_group_bootstrap_95_percent,null,...c.chrF.paired_group_bootstrap_95_percent]];
  for(const [dst,src]of [['B','D'],['E','E'],['H','F']])matrix.getRange(`${dst}${n}`).formulas=[[`=${src}10-${src}${other}`]];
}
matrix.getRange('B19:D20').setNumberFormat('0.00000');matrix.getRange('E19:J20').setNumberFormat('0.000');
matrix.getRange('A24:J24').format.rowHeight=32;
matrix.getRange('A21').values=[['评分来源：metricx-checkpoint-preview-20260923-c250、c500、c750；逐组日志保存前750组快照。']];
detail.getRange('A1').values=[['GRPO C 前750组训练记录']];
detail.getRange('A2').values=[['固定到第750组；训练仍在继续。最后一列说明是否实际计算梯度。原日志的未计算项为0，不能解释成测得0。']];
const fields=['step','segment_id','optimizer_updates','zero_variance_groups','mean_reward','reward_std','loss','gradient_norm_before_clip','learning_rate','sampling_seconds','reward_seconds','seconds','completion_tokens','caps','empty','max_logp_difference','max_candidate_mean_logp_difference','peak_metal_gb','active_metal_gb','mean_metricx_raw','mean_bleu','mean_diversity','mean_length'];
for(let row=505;row<=754;row++)detail.getRange(`A${row}:Y${row}`).copyFrom(detail.getRange('A504:Y504'),'all');
detail.getRange('A505:Y754').values=logs.slice(500).map((r,j)=>['C',...fields.map(k=>r[k]),r.optimizer_updates>logs[j+499].optimizer_updates?'是':'否']);
detail.getRange('A505:Y754').format={font:{name:'Helvetica Neue',size:11,color:'#293647'},rowHeight:25};
detail.getRange('F505:I754').setNumberFormat('0.00000');detail.getRange('H505:J754').setNumberFormat('0.00E+00');detail.getRange('I505:I754').setNumberFormat('0.00000');detail.getRange('K505:M754').setNumberFormat('0.000');detail.getRange('Q505:R754').setNumberFormat('0.000000');detail.getRange('S505:X754').setNumberFormat('0.0000');
resizeTable(detail,'MetricXGRPOPreviewTraining','A4:Y754');
const charts=matrix.charts.items;
if(charts.length!==8)throw new Error('Unexpected GRPO chart count');
for(const [i,category,score,deep,metric]of [[0,'P','Q','R','D'],[1,'T','U','V','E']]){
  matrix.getRange(`${category}108`).values=[['750']];
  matrix.getRange(`${score}108:${deep}108`).formulas=[[`=${metric}10`,`=${metric}9`]];
  for(const s of charts[i].series.items){s.formula=s.formula.replace('$107','$108');s.categoryFormula=s.categoryFormula.replace('$107','$108');}
}
// Keep all historical helper cells intact. Extend the six existing chart series
// using a contiguous 15-window helper range in the previously empty X:AO area.
const curves=[['F','mean_reward','0.00','AVERAGE'],['U','mean_metricx_raw','0.00','AVERAGE'],['I','gradient_norm_before_clip','0.0','NONZERO'],['M','seconds','0.00','AVERAGE'],['S','peak_metal_gb','0.00','MAX'],['Q','max_logp_difference','0.000000','MAX']];
const colName=index=>{let s='';for(let n=index+1;n>0;n=Math.floor((n-1)/26))s=String.fromCharCode(65+(n-1)%26)+s;return s;};
if(matrix.getRange('X112:AN127').values.flat().some(v=>v!==null&&v!==''))throw new Error('Curve extension helper cells occupied');
for(let m=0;m<curves.length;m++){
  const [col,key,format,fn]=curves[m],x=colName(23+m*3),y=colName(24+m*3);
  matrix.getRange(`${x}112:${y}112`).values=[['源文组序号','C']];
  for(let w=0;w<15;w++){
    const row=113+w,first=5+w*50,last=first+49,range=`'GRPO训练明细'!${col}${first}:${col}${last}`;
    matrix.getRange(`${x}${row}`).values=[[String((w+1)*50)]];
    matrix.getRange(`${y}${row}`).formulas=[[fn==='NONZERO'?`=AVERAGEIF(${range},">0")`:`=${fn}(${range})`]];
    const values=logs.slice(w*50,w*50+50).map(r=>r[key]).filter(v=>fn!=='NONZERO'||v>0);
    const expected=fn==='MAX'?Math.max(...values):values.reduce((a,b)=>a+b,0)/values.length;
    const actual=matrix.getRange(`${y}${row}`).values[0][0];
    if(typeof actual!=='number'||Math.abs(actual-expected)>Math.max(1e-10,Math.abs(expected)*1e-10))throw new Error('Curve formula does not reconcile');
  }
  matrix.getRange(`${y}113:${y}127`).setNumberFormat(format);
  charts[m+2].series.items[0].formula=`'GRPO检查点'!$${y}$113:$${y}$127`;
  charts[m+2].series.items[0].categoryFormula=`'GRPO检查点'!$${x}$113:$${x}$127`;
}
if(JSON.stringify({values:review.getRange('A4:S204').values,formulas:review.getRange('A4:S204').formulas})!==oldReview)throw new Error('Old review values or annotations changed');
if(JSON.stringify({values:detail.getRange('A4:Y504').values,formulas:detail.getRange('A4:Y504').formulas})!==oldDetail)throw new Error('Old training detail changed');
// Row 10 is the only added summary row in the old summary footprint.
const matrixOld=JSON.parse(oldMatrix),nowValues=matrix.getRange('A4:J18').values,nowFormulas=matrix.getRange('A4:J18').formulas;
nowValues[6]=matrixOld.values[6];nowFormulas[6]=matrixOld.formulas[6];
if(JSON.stringify({values:nowValues,formulas:nowFormulas})!==oldMatrix)throw new Error('Old checkpoint results changed');
for(const name of frozenSheets)if(fingerprint(name)!==snapshots.get(name))throw new Error('Unrelated sheet changed: '+name);
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:40},summary:'C750 append formula scan'});
await fs.writeFile(path.join(folder,'metricx-c750-formula-scan.ndjson'),scan.ndjson);
console.log((await wb.inspect({kind:'table',range:'GRPO检查点!A4:I10',include:'values,formulas',tableMaxRows:7,tableMaxCols:9,maxChars:3000})).ndjson);
for(const [name,range,file]of [['逐条对照','R4:T7','metricx-c750-review.png'],['GRPO检查点','A1:J24','metricx-c750-matrix.png'],['GRPO检查点','A25:N42','metricx-c750-validation-charts.png'],['GRPO检查点','A45:N62','metricx-c750-training-1.png'],['GRPO检查点','A65:N82','metricx-c750-training-2.png'],['GRPO检查点','A85:N102','metricx-c750-training-3.png'],['GRPO训练明细','A746:J754','metricx-c750-detail.png']])await render(name,range,file);
await(await SpreadsheetFile.exportXlsx(wb)).save(staging);
if(digest(await fs.readFile(target))!==oldHash)throw new Error('Workbook changed during staging; annotations retained on disk');
await write(receiptPath,{status:'STAGED',utc:new Date().toISOString(),prior_sha256:oldHash,staged_sha256:digest(await fs.readFile(staging)),source_report:path.relative(root,report),source_manifest_sha256:digest(await fs.readFile(path.join(report,'manifest.json'))),training_snapshot_sha256:digest(await fs.readFile(trainSnapshot)),old_review_values_formulas_and_notes_unchanged:true,old_500_training_groups_unchanged:true,unrelated_sheets_unchanged:frozenSheets,added_translations:200,training_groups:750,chart_count:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),sheets:wb.worksheets.items.map(s=>s.name),builder_sha256:digest(await fs.readFile(fileURLToPath(import.meta.url)))});
console.log(JSON.stringify({status:'STAGED',prior_sha256:oldHash,added_translations:200,training_groups:750}));
