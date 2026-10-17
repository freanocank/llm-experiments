import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {SpreadsheetFile, FileBlob} from '@oai/artifact-tool';
import JSZip from 'jszip';

const queue = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(queue, '../..');
const folder = path.join(root, 'reports/workbook-2026-09-22/outputs/export-04');
const input = path.join(folder, '实验记录与译文评价.xlsx');
const staged = path.join(folder, '.epochs-completion-staging.xlsx');
const receiptPath = path.join(queue, 'epochs-workbook-update-receipt.json');
const digest = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const read = async p => JSON.parse(await fs.readFile(p, 'utf8'));
const write = async (p, v) => fs.writeFile(p, JSON.stringify(v, null, 2) + '\n');

// Artifact Tool authors the cells, tables, and charts. Its documented API has
// no active-tab setter, so retain the original view XML after export only.
async function preserveOriginalViews() {
  const before = await JSZip.loadAsync(await fs.readFile(input));
  const after = await JSZip.loadAsync(await fs.readFile(staged));
  const get = (zip, part) => zip.file(part).async('string');
  const attrs = text => Object.fromEntries([...text.matchAll(/([\w:]+)="([^"]*)"/g)]
    .map(m => [m[1], m[2]]));
  const sheetParts = async zip => {
    const rels = new Map([...((await get(zip, 'xl/_rels/workbook.xml.rels'))
      .matchAll(/<(?:\w+:)?Relationship\b[^>]*>/g))].map(m => {
        const a = attrs(m[0]);
        return [a.Id, path.posix.resolve('/xl', a.Target).slice(1)];
      }));
    return new Map([...((await get(zip, 'xl/workbook.xml'))
      .matchAll(/<(?:\w+:)?sheet\b[^>]*>/g))].map(m => {
        const a = attrs(m[0]);
        return [a.sheetId, {part: rels.get(a['r:id']), name: a.name}];
      }));
  };
  const oldParts = await sheetParts(before), newParts = await sheetParts(after);
  const originalBook = await get(before, 'xl/workbook.xml');
  let exportedBook = await get(after, 'xl/workbook.xml');
  const bookViews = /<x:bookViews\b[\s\S]*?<\/x:bookViews>/;
  const originalViews = originalBook.match(bookViews)?.[0];
  if (originalViews) {
    if (!exportedBook.includes('<x:sheets>')) throw new Error('Unknown workbook XML namespace');
    exportedBook = bookViews.test(exportedBook) ? exportedBook.replace(bookViews, originalViews)
      : exportedBook.replace('<x:sheets>', originalViews + '<x:sheets>');
    after.file('xl/workbook.xml', exportedBook);
  }
  const restored = [];
  for (const [id, old] of oldParts) {
    const next = newParts.get(id);
    if (!next || next.name !== old.name) throw new Error('Worksheet identity changed');
    const originalXml = await get(before, old.part);
    const exportedXml = await get(after, next.part);
    const pattern = /<x:sheetViews\b[\s\S]*?<\/x:sheetViews>/;
    const views = originalXml.match(pattern)?.[0];
    if (!views || !pattern.test(exportedXml)) throw new Error('Original worksheet view unavailable');
    after.file(next.part, exportedXml.replace(pattern, views));
    restored.push(old.name);
  }
  await fs.writeFile(staged, await after.generateAsync({type: 'nodebuffer',
    compression: 'DEFLATE', compressionOptions: {level: 6}}));
  return restored;
}

if (process.argv.includes('--commit')) {
  const receipt = await read(receiptPath);
  const verification = await read(path.join(queue, 'epochs-workbook-preservation-check.json'));
  const visual = await read(path.join(queue, 'epochs-workbook-visual-check.json'));
  if (visual.status !== 'PASS' || visual.staged_sha256 !== receipt.staged_sha256) throw new Error('Visual review has not passed for staged file');
  if (receipt.status !== 'STAGED' || verification.status !== 'PASS' ||
      digest(await fs.readFile(input)) !== receipt.prior_sha256 ||
      digest(await fs.readFile(staged)) !== receipt.staged_sha256 ||
      verification.source_sha256 !== receipt.prior_sha256 ||
      verification.staged_sha256 !== receipt.staged_sha256) {
    throw new Error('Workbook changed or preservation check failed; no overwrite');
  }
  const backup = path.join(folder, '.backups',
    `epochs-completion-${new Date().toISOString().replaceAll(':', '-')}.xlsx.bak`);
  await fs.mkdir(path.dirname(backup), {recursive: true});
  await fs.copyFile(input, backup, 1);
  await fs.rename(staged, input);
  receipt.status = 'COMMITTED';
  receipt.backup = backup;
  receipt.committed_utc = new Date().toISOString();
  receipt.current_sha256 = digest(await fs.readFile(input));
  await write(receiptPath, receipt);
  console.log(JSON.stringify(receipt));
  process.exit(0);
}


const sourceHash = digest(await fs.readFile(input));
const isRender = process.argv.includes('--render-staged');
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(isRender ? staged : input));
const review = wb.worksheets.getItem('逐条对照');
const added = ['v2轮数对照', 'v2续训记录', 'v2轮数逐条'];
async function renderViews(items) {
  for (const [sheetName,range,file] of items) {
    const blob=await wb.render({sheetName,range,scale:1,format:'png'});
    await fs.writeFile(path.join(queue,file),new Uint8Array(await blob.arrayBuffer()));
  }
}
const afterViews=[
  ['逐条对照','AY4:BA7','epochs-main-after.png'],
  ['v2轮数对照','A1:I9','epochs-summary-after.png'],
  ['v2轮数对照','A11:F29','epochs-intervals-after.png'],
  ['v2轮数对照','A36:M52','epochs-comet-bleu-after.png'],
  ['v2轮数对照','A54:M78','epochs-chrf-validation-after.png'],
  ['v2续训记录','A1:I10','epochs-steps-after.png'],
  ['v2续训记录','K5:P12','epochs-windows-after.png'],
  ['v2续训记录','R5:AA41','epochs-loss-gradient-after.png'],
  ['v2续训记录','R43:AA79','epochs-time-memory-after.png'],
  ['v2续训记录','R81:AA98','epochs-tokens-after.png'],
  ['v2轮数逐条','A1:J6','epochs-review-after.png'],
  ['v2轮数逐条','K4:R9','epochs-scores-after.png']
];
if(process.argv.includes('--inspect')) {
  await renderViews([
    ['逐条对照','AX4:BA7','epochs-main-before.png'],
    ['v2秩对照','A1:I9','epochs-summary-before.png'],
    ['v2秩逐条','E4:J6','epochs-review-before.png']
  ]);
  const inspection=await wb.inspect({kind:'table',range:'逐条对照!AX4:BB6',include:'values,formulas',tableMaxRows:3,tableMaxCols:5,maxChars:2500});
  const record={source_sha256:sourceHash,sheets:wb.worksheets.items.map(s=>s.name),
    charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),
    append_range:review.getRange('AZ4:BA204').values,
    final_headers:review.getRange('AX4:BB4').values,inspection:inspection.ndjson};
  await write(path.join(queue,'epochs-workbook-before.json'),record);
  console.log(JSON.stringify({status:'INSPECTED',source_sha256:sourceHash,sheets:record.sheets.length,charts:record.charts,last_headers:record.final_headers}));
  process.exit(0);
}
if(isRender) {
  await renderViews(afterViews);
  console.log(JSON.stringify({status:'RENDERED_SAVED_STAGING',sha256:digest(await fs.readFile(staged))}));
  process.exit(0);
}
if(!process.argv.includes('--stage'))throw new Error('Use --inspect, --stage, --render-staged or --commit');
const before=await read(path.join(queue,'epochs-workbook-before.json'));
if(before.source_sha256!==sourceHash)throw new Error('Workbook changed after inspection; inspect current annotations first');
if(wb.worksheets.items.length!==43 || wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)!==97 ||
   wb.worksheets.items.some(s=>added.includes(s.name)))throw new Error('Unexpected workbook structure; no overwrite');
const report=path.join(root,'reports/sft-v2-rank16-epochs-20260924');
const progress=path.join(root,'reports/sft-v2-rank16-epochs-progress-20260924-final');
const summary=await read(path.join(report,'summary.json'));
const rows=await read(path.join(report,'comparison.local.json'));
const audit=await read(path.join(queue,'continuation-independent-audit-20260924.json'));
const curveAudit=await read(path.join(queue,'continuation-final-curve-verification.json'));
if(audit.status!=='PASS'||curveAudit.status!=='PASS')throw new Error('Source verification incomplete');
for(const [rel,hash] of Object.entries(audit.sources))if(digest(await fs.readFile(path.join(root,rel)))!==hash)throw new Error('Audited source changed '+rel);
if(digest(await fs.readFile(path.join(progress,'manifest.json')))!==curveAudit.source_manifest_sha256)throw new Error('Curve source changed');
const result=summary.result;
const steps=(await fs.readFile(path.join(progress,'train_steps_snapshot.jsonl'),'utf8')).trim().split('\n').map(JSON.parse);
const plot=await read(path.join(progress,'plot_data.json'));
if(rows.length!==200||steps.length!==10392||plot.windows.length!==104||result.selected_step!==6928)throw new Error('Source accounting differs');
const parents=await read(path.join(root,'reports/sft-v2-rank16-resumed-20260924/comparison.local.json'));
const parentById=new Map(parents.map(r=>[r.segment_id,r]));
const previous=review.getRange('A4:AY204').values;
const previousFormulas=review.getRange('A4:AY204').formulas;
if(previous[0][9]!=='我的评价'||previous[0][10]!=='条目ID'||review.getRange('AZ4:BA204').values.flat().some(v=>v!=null&&v!==''))throw new Error('Append range occupied');
const byId=new Map(rows.map(r=>[r.segment_id,r]));
for(const old of previous.slice(1)) {
  const r=byId.get(old[10]);
  if(!r||old[1]!==r.source||old[2]!==r.reference)throw new Error('Existing review population differs');
}
const font='Helvetica Neue';
const header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:44};
const body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
for(const [col,arm,label] of [
  ['AZ','epoch_1p25','v2 SFT rank16 1.25轮（8660步）'],
  ['BA','epoch_1p5','v2 SFT rank16 1.5轮（10392步）']
]) {
  review.getRange(col+'4:'+col+'204').copyFrom(review.getRange('AY4:AY204'),'all');
  review.getRange(col+'4').values=[[label]];
  review.getRange(col+'4').format={...header,rowHeight:review.getRange('A4').format.rowHeight};
  review.getRange(col+'5:'+col+'204').values=previous.slice(1).map(r=>[byId.get(r[10])[arm]]);
  review.getRange(col+'5:'+col+'204').format=body;
  review.getRange(col+':'+col).format.columnWidth=38;
}
const table=review.tables.items.find(t=>t.name==='TranslationReview');
if(!table)throw new Error('Review table absent');
const opts=Object.fromEntries(['style','showHeaders','showTotals','showBandedColumns','showFilterButton'].map(k=>[k,table[k]]));
table.delete();
const widened=review.tables.add('A4:BA204',true,'TranslationReview');
for(const [k,v] of Object.entries(opts))if(v!==undefined)widened[k]=v;

const summarySheet=wb.worksheets.add(added[0]),training=wb.worksheets.add(added[1]),pairs=wb.worksheets.add(added[2]);
for(const sh of [summarySheet,training,pairs]) {
  sh.showGridLines=false;
  sh.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};
}
summarySheet.getRange('A1:M79').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};
summarySheet.getRange('A:M').format.columnWidth=13;
summarySheet.getRange('A:A').format.columnWidth=25;
summarySheet.getRange('A1').values=[['固定语料的 SFT 轮数对照']];
summarySheet.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};
summarySheet.getRange('A2').values=[['同一6928条真实语料、全32层rank16、学习率5e-6；从6928步恢复原Adam，新增3464步。']];
summarySheet.getRange('A3').values=[['同一200条开发验证，21组。DeepSeek为原固定单轮缓存；全部端点均报告。']];
summarySheet.getRange('A5:I5').values=[['系统','COMET','BLEU','chrF','验证loss','累计步数','训练轮数','训练条目','累计监督token']];
summarySheet.getRange('A5:I5').format=header;
const arms=['epoch_1p0','epoch_1p25','epoch_1p5','deepseek_original'];
const labels=['SFT 1轮','SFT 1.25轮','SFT 1.5轮','DeepSeek 原单轮'];
const tokenTotal=step=>steps.slice(0,step).reduce((n,s)=>n+s.supervised_tokens,0);
summarySheet.getRange('A6:I9').values=arms.map((arm,i)=>[
  labels[i],summary.aggregate_metrics.COMET[arm],summary.aggregate_metrics.BLEU[arm],summary.aggregate_metrics.chrF[arm],
  i<3?result.checkpoints[i].loss:null,i<3?result.checkpoints[i].step:null,i<3?result.checkpoints[i].epoch:null,
  i<3?6928:null,i<3?tokenTotal(result.checkpoints[i].step):null]);
summarySheet.getRange('B6:B9').setNumberFormat('0.00000');
summarySheet.getRange('C6:D9').setNumberFormat('0.000');
summarySheet.getRange('E6:E9').setNumberFormat('0.00000');
summarySheet.getRange('F6:F9').setNumberFormat('#,##0');
summarySheet.getRange('G6:G9').setNumberFormat('0.00');
summarySheet.getRange('H6:I9').setNumberFormat('#,##0');
summarySheet.getRange('A11:F11').values=[['配对差值','指标','均值差','95%下界','95%上界','重采样次数']];
summarySheet.getRange('A11:F11').format=header;
const contrastPairs=[
  ['epoch_1p25_minus_epoch_1p0','1.25轮 − 1轮',7,6],
  ['epoch_1p5_minus_epoch_1p0','1.5轮 − 1轮',8,6],
  ['epoch_1p5_minus_epoch_1p25','1.5轮 − 1.25轮',8,7],
  ['epoch_1p25_minus_deepseek_original','1.25轮 − DeepSeek',7,9],
  ['epoch_1p5_minus_deepseek_original','1.5轮 − DeepSeek',8,9]];
const intervals=[];
for(const [key,label] of contrastPairs)for(const metric of ['COMET','BLEU','chrF']) {
  const v=summary.contrasts[key][metric];intervals.push([label,metric,v.delta,...v.paired_group_bootstrap_95_percent,2000]);
}
summarySheet.getRange('A12:F26').values=intervals;
contrastPairs.forEach(([key,label,c,r],i)=>['B','C','D'].forEach((col,j)=>summarySheet.getRange('C'+(12+i*3+j)).formulas=[['='+col+c+'-'+col+r]]));
summarySheet.getRange('C12:E26').setNumberFormat('0.00000');
summarySheet.getRange('A28').values=[['按预定最低验证loss选择第6928步（1轮）。两次续训的COMET与BLEU均值均低于1轮。']];
summarySheet.getRange('A29').values=[['COMET差值区间低于0，BLEU区间跨0；单种子、重复开发探索，区间未作多重校正。']];
summarySheet.getRange('A31:G31').values=[['训练轮数','SFT COMET','DeepSeek COMET','SFT BLEU','DeepSeek BLEU','SFT chrF','DeepSeek chrF']];
summarySheet.getRange('A31:G31').format=header;
summarySheet.getRange('A32:A34').values=labels.slice(0,3).map(x=>[x]);
summarySheet.getRange('B32:G34').formulas=[6,7,8].map(i=>['=B'+i,'=B$9','=C'+i,'=C$9','=D'+i,'=D$9']);
summarySheet.getRange('B32:C34').setNumberFormat('0.00000');
summarySheet.getRange('D32:G34').setNumberFormat('0.000');
function chart(sh,kind,ranges,title,start,end,format) {
  const source=ranges.map(r=>sh.getRange(r));
  const c=sh.charts.add(kind,source.length===1?source[0]:source);
  c.title=title;c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.hasLegend=c.series.items.length>1;
  c.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};
  c.xAxis={axisType:'textAxis',tickLabelPosition:'low',textStyle:{typeface:font,fontSize:10}};
  c.yAxis={numberFormatCode:format,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};
  c.series.items.forEach((s,i)=>{s.fill=['#2D5278','#CA8A2D'][i%2];});
  c.setPosition(start,end);return c;
}
chart(summarySheet,'line',['A31:C34'],'COMET与固定DeepSeek对照','A36','G52','0.000');
chart(summarySheet,'line',['A31:A34','D31:D34','E31:E34'],'BLEU与固定DeepSeek对照','G36','M52','0.0');
chart(summarySheet,'line',['A31:A34','F31:F34','G31:G34'],'chrF与固定DeepSeek对照','A54','G70','0.0');
summarySheet.getRange('A72:D72').values=[['训练轮数','累计步数','验证loss','预定规则选点']];
summarySheet.getRange('A72:D72').format=header;
summarySheet.getRange('A73:D75').values=result.checkpoints.map(c=>[c.epoch+'轮',c.step,c.loss,c.step===result.selected_step?'选中':'未选中']);
summarySheet.getRange('C73:C75').setNumberFormat('0.00000');
chart(summarySheet,'line',['A72:A75','C72:C75'],'三个预定节点的验证loss','G54','M70','0.00');
summarySheet.getRange('A77').values=[['最终测试与挑战集未使用。chrF和语义指标可能不同向；全部原始译文和人工评价格保留。']];
summarySheet.getRange('A78').values=[['来源：sft-v2-rank16-epochs-20260924/summary.json；continuation-independent-audit-20260924.json。']];

training.getRange('A1').values=[['rank16完整训练记录与续训曲线']];
training.getRange('A2').values=[['1–6928步继承原记录；6929–10392步为本次续训，恢复Adam，累计289933监督token。']];
training.getRange('A3').values=[['每行一次参数更新。时间包含继承记录，不能当作本次墙钟耗时；Metal峰值仅属于各训练进程。']];
training.getRange('A5:I5').values=[['步数','条目ID','训练loss','裁剪前梯度范数','更新秒数','序列token','监督token','Metal峰值GB','Metal活动GB']];
training.getRange('A5:I5').format=header;
training.getRange('A6:I10397').values=steps.map(s=>[s.step,s.segment_id,s.loss,s.gradient_norm_before_clip,s.seconds,s.complete_tokens,s.supervised_tokens,s.peak_metal_gb,s.active_metal_gb]);
training.getRange('A6:I10397').format={font:{name:font,size:11,color:'#293647'},rowHeight:23};
training.getRange('A:I').format.columnWidth=14;training.getRange('B:B').format.columnWidth=29;
training.getRange('C6:E10397').setNumberFormat('0.00000');training.getRange('H6:I10397').setNumberFormat('0.000');
training.tables.add('A5:I10397',true,'V2EpochTrainingSteps');training.freezePanes.freezeRows(5);
training.getRange('K5:P5').values=[['窗口末步','窗口加权loss','平均梯度范数','平均更新秒数','峰值GB','累计监督token']];
training.getRange('K5:P5').format=header;training.getRange('K:P').format.columnWidth=18;
training.getRange('K6:K109').values=plot.windows.map(w=>[w.last_step]);
training.getRange('L6:P109').formulas=plot.windows.map(w=>{
  const lo=w.first_step+5,hi=w.last_step+5;
  return ['=SUMPRODUCT(C'+lo+':C'+hi+',G'+lo+':G'+hi+')/SUM(G'+lo+':G'+hi+')',
    '=AVERAGE(D'+lo+':D'+hi+')','=AVERAGE(E'+lo+':E'+hi+')','=MAX(H'+lo+':H'+hi+')','=SUM(G$6:G'+hi+')'];
});
training.getRange('L6:O109').setNumberFormat('0.00000');training.getRange('P6:P109').setNumberFormat('#,##0');
for(const [col,title,start,end,format] of [
  ['L','训练loss：100步参考token加权','R5','AA22','0.00'],['M','平均裁剪前梯度范数','R24','AA41','0.0'],
  ['N','平均更新秒数','R43','AA60','0.00'],['O','进程Metal峰值GB','R62','AA79','0.0'],
  ['P','累计监督token','R81','AA98','#,##0']
])chart(training,'line',['K5:K109',col+'5:'+col+'109'],title,start,end,format);

pairs.getRange('A1').values=[['同条目的训练轮数与DeepSeek译文对照']];
pairs.getRange('A2').values=[['H列填写偏好，I列自由评价；原主表J列及所有旧评价保持不变。自动分数在右侧。']];
pairs.getRange('A4:R4').values=[['序号','本地化键','英文原文','项目参考译文','SFT 1轮','SFT 1.25轮','SFT 1.5轮','偏好系统','我的评价','DeepSeek 原单轮','1轮\nCOMET','1.25轮\nCOMET','1.5轮\nCOMET','DeepSeek\nCOMET','1.25轮减1轮','1.5轮减1轮','条目ID','分组ID']];
pairs.getRange('A4:R4').format=header;
pairs.getRange('A5:R204').values=rows.map((r,i)=>[i+1,parentById.get(r.segment_id).key,r.source,r.reference,r.epoch_1p0,r.epoch_1p25,r.epoch_1p5,null,null,r.deepseek_original,r.epoch_1p0_COMET,r.epoch_1p25_COMET,r.epoch_1p5_COMET,r.deepseek_original_COMET,null,null,r.segment_id,r.group_id]);
pairs.getRange('O5:P204').formulas=rows.map((r,i)=>['=L'+(i+5)+'-K'+(i+5),'=M'+(i+5)+'-K'+(i+5)]);
pairs.getRange('A5:R204').format={...body,rowHeight:120};
pairs.getRange('A:A').format.columnWidth=7;pairs.getRange('B:B').format.columnWidth=28;
pairs.getRange('C:G').format.columnWidth=38;pairs.getRange('H:H').format.columnWidth=16;pairs.getRange('I:J').format.columnWidth=38;
pairs.getRange('K:P').format.columnWidth=18;pairs.getRange('Q:R').format.columnWidth=30;
pairs.getRange('H5:I204').format.fill='#FFF2CC';
pairs.getRange('H5:H204').dataValidation={rule:{type:'list',values:['1轮','1.25轮','1.5轮','DeepSeek','并列','均需修改']}};
pairs.getRange('K5:P204').setNumberFormat('0.00000');
rows.forEach((r,i)=>{
  const values=[r.source,r.reference,r.epoch_1p0,r.epoch_1p25,r.epoch_1p5,r.deepseek_original];
  const lines=Math.max(...values.map(value=>value.split('\n').reduce((n,line)=>n+Math.max(1,Math.ceil([...line].reduce((w,c)=>w+(c.codePointAt(0)>255?14:7),0)/266)),0)));
  pairs.getRange('A'+(i+5)+':R'+(i+5)).format.rowHeight=Math.min(405,Math.max(120,lines*16+24));
});
pairs.tables.add('A4:R204',true,'V2EpochTranslationReview');pairs.freezePanes.freezeRows(4);
if(JSON.stringify(review.getRange('A4:AY204').values)!==JSON.stringify(previous)||
   JSON.stringify(review.getRange('A4:AY204').formulas)!==JSON.stringify(previousFormulas))throw new Error('Old reviewer values changed');
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20},summary:'SFT epochs formula scan'});
await fs.writeFile(path.join(queue,'epochs-workbook-formula-scan.ndjson'),scan.ndjson);
console.log(JSON.stringify({stage:'cells_and_charts_built',new_sheets:added,charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)}));
await renderViews(afterViews);
console.log(JSON.stringify({stage:'export_started',heap_gb:process.memoryUsage().heapUsed/1e9}));
await (await SpreadsheetFile.exportXlsx(wb)).save(staged);
if(digest(await fs.readFile(input))!==sourceHash)throw new Error('Original workbook changed during staging');
const views=await preserveOriginalViews();
const receipt={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceHash,staged_sha256:digest(await fs.readFile(staged)),
  report_manifest_sha256:digest(await fs.readFile(path.join(report,'analysis-manifest.json'))),
  new_sheets:added,appended_columns:'AZ:BA',candidate_rows:400,manual_review_rows:200,new_manual_columns:['H','I'],
  preserved_manual_columns:['逐条对照!J','共享资料逐条!L:M','v2秩逐条!G:H'],preserved_original_views:views,
  chart_count:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)};
await write(receiptPath,receipt);console.log(JSON.stringify(receipt));
