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
const staged = path.join(folder, '.rank16-completion-staging.xlsx');
const receiptPath = path.join(queue, 'rank16-workbook-update-receipt.json');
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
  const verification = await read(path.join(queue, 'rank16-workbook-preservation-check.json'));
  const visual = await read(path.join(queue, 'rank16-workbook-visual-check.json'));
  if (visual.status !== 'PASS' || visual.staged_sha256 !== receipt.staged_sha256) throw new Error('Visual review has not passed for staged file');
  if (receipt.status !== 'STAGED' || verification.status !== 'PASS' ||
      digest(await fs.readFile(input)) !== receipt.prior_sha256 ||
      digest(await fs.readFile(staged)) !== receipt.staged_sha256 ||
      verification.source_sha256 !== receipt.prior_sha256 ||
      verification.staged_sha256 !== receipt.staged_sha256) {
    throw new Error('Workbook changed or preservation check failed; no overwrite');
  }
  const backup = path.join(folder, '.backups',
    `rank16-completion-${new Date().toISOString().replaceAll(':', '-')}.xlsx.bak`);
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
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(process.argv.includes('--repair-layout') ? staged : input));
if (process.argv.includes('--repair-layout')) {
  for (const name of ['v2秩训练','v2秩逐条']) wb.worksheets.getItem(name).getRange('A1').format.rowHeight = 32;
  const scores = wb.worksheets.getItem('v2秩逐条');
  scores.getRange('J:M').format.columnWidth = 18;
  scores.getRange('J4:L4').values = [['rank8\nCOMET','rank16\nCOMET','DeepSeek\nCOMET']];
  for (const [sheetName,range,file] of [
    ['v2秩训练','A1:I10','rank16-steps-after.png'],['v2秩逐条','A1:I6','rank16-review-after.png'],
    ['v2秩逐条','J4:N9','rank16-scores-after.png']]) {
    const image = await wb.render({sheetName,range,scale:1,format:'png'});
    await fs.writeFile(path.join(queue,file),new Uint8Array(await image.arrayBuffer()));
  }
  await (await SpreadsheetFile.exportXlsx(wb)).save(staged);
  await preserveOriginalViews();
  if (digest(await fs.readFile(input)) !== sourceHash) throw new Error('Original changed during layout repair');
  const receipt = await read(receiptPath);
  receipt.staged_sha256 = digest(await fs.readFile(staged));
  receipt.layout_repair = 'Height for two new titles and wider, wrapped score headers; original sheets unchanged';
  await write(receiptPath,receipt);console.log(JSON.stringify(receipt));process.exit(0);
}
const review = wb.worksheets.getItem('逐条对照');
if (process.argv.includes('--inspect')) {
  for (const [sheetName, range, file] of [
    ['逐条对照', 'AV4:AY7', 'rank16-review-before.png'],
    ['共享资料矩阵', 'A1:J11', 'rank16-style-before.png'],
  ]) {
    const image = await wb.render({sheetName, range, scale: 1, format: 'png'});
    await fs.writeFile(path.join(queue, file), new Uint8Array(await image.arrayBuffer()));
  }
  const result = {source_sha256: sourceHash, sheets: wb.worksheets.items.map(s => s.name),
    charts: wb.worksheets.items.reduce((n,s) => n + s.charts.items.length, 0),
    last_headers: review.getRange('AV4:AZ4').values, first_id: review.getRange('K5').values};
  await write(path.join(queue, 'rank16-workbook-before.json'), result);
  console.log(JSON.stringify(result)); process.exit(0);
}
if (!process.argv.includes('--stage')) throw new Error('Use --inspect, --stage, or --commit');
const report = path.join(root, 'reports/sft-v2-rank16-resumed-20260924');
const pairedDir = path.join(root, 'reports/sft-v2-rank16-vs-rank8-20260924');
const progress = path.join(root, 'reports/sft-v2-rank16-resume-progress-20260924-final');
const summary = await read(path.join(pairedDir, 'summary.json'));
const pairRows = await read(path.join(pairedDir, 'comparison.local.json'));
const fullRows = await read(path.join(report, 'comparison.local.json'));
const audit = await read(path.join(queue, 'rank16-independent-audit.json'));
if (audit.status !== 'PASS' || audit.report_manifest_sha256 !== digest(await fs.readFile(path.join(report, 'analysis-manifest.json'))) ||
    audit.paired_manifest_sha256 !== digest(await fs.readFile(path.join(pairedDir, 'manifest.json')))) throw new Error('Source audit missing or changed');
const result = (await read(path.join(report, 'summary.json'))).results[summary.candidate_arm];
const run = path.join(root, 'runs/2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01');
const steps = (await fs.readFile(path.join(run, 'logs/train_steps.jsonl'), 'utf8')).trim().split('\n').map(JSON.parse);
const controlRun = path.join(root, 'runs/2026-09-23_sft_expanded_depth32_lore_ui_01');
const controlResult = await read(path.join(controlRun, 'outputs/result.json'));
const plot = await read(path.join(progress, 'plot_data.json'));
const added = ['v2秩对照', 'v2秩训练', 'v2秩逐条'];
if (wb.worksheets.items.length !== 40 || wb.worksheets.items.some(s => added.includes(s.name)) ||
    wb.worksheets.items.reduce((n,s) => n + s.charts.items.length, 0) !== 88) throw new Error('Existing workbook structure changed');
const previous = review.getRange('A4:AX204').values;
const previousFormulas = review.getRange('A4:AX204').formulas;
if (previous[0][9] !== '我的评价' || previous[0][10] !== '条目ID' ||
    review.getRange('AY4:AY204').values.flat().some(v => v != null && v !== '')) throw new Error('Review append range occupied');
const byId = new Map(fullRows.map((r,i) => [r.segment_id, {...r,...pairRows[i]}]));
for (const old of previous.slice(1)) {
  const r = byId.get(old[10]);
  if (!r || r.source !== old[1] || r.reference !== old[2]) throw new Error('Review identity differs');
}
const font = 'Helvetica Neue';
const header = {fill: '#2D5278', font: {name:font,size:11,bold:true,color:'#FFFFFF'},
  wrapText:true,verticalAlignment:'center',rowHeight:44};
const body = {font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
review.getRange('AY4:AY204').copyFrom(review.getRange('AX4:AX204'),'all');
review.getRange('AY4').values = [['v2 SFT 全32层 rank16（6928步选点）']];
review.getRange('AY4').format = {...header,rowHeight:review.getRange('A4').format.rowHeight};
review.getRange('AY5:AY204').values = previous.slice(1).map(r => [byId.get(r[10]).candidate]);
review.getRange('AY5:AY204').format = body;
review.getRange('AY:AY').format.columnWidth = 38;
const table = review.tables.items.find(t => t.name === 'TranslationReview');
if (!table) throw new Error('Review table absent');
const opts = Object.fromEntries(['style','showHeaders','showTotals','showBandedColumns','showFilterButton'].map(k => [k,table[k]]));
table.delete();
const widened = review.tables.add('A4:AY204',true,'TranslationReview');
for (const [k,v] of Object.entries(opts)) if (v !== undefined) widened[k] = v;

const summarySheet = wb.worksheets.add(added[0]);
const training = wb.worksheets.add(added[1]);
const pairs = wb.worksheets.add(added[2]);
for (const sh of [summarySheet, training, pairs]) {
  sh.showGridLines = false;
  sh.getRange('A1').format.font = {name:font,size:17,bold:true};
}
summarySheet.getRange('A1:M98').format = {font:{name:font,size:11,color:'#293647'},rowHeight:25};
summarySheet.getRange('A:M').format.columnWidth = 13;
summarySheet.getRange('A:A').format.columnWidth = 24;
summarySheet.getRange('A1').values = [['固定真实语料的 rank8 / rank16 对照']];
summarySheet.getRange('A1').format.font = {name:font,size:17,bold:true};
summarySheet.getRange('A2').values = [['同一6928条、193092监督token、全32层、学习率5e-6、batch1；唯一训练变量为LoRA rank。']];
summarySheet.getRange('A3').values = [['共同200条开发验证，21组；每组按预先声明的七节点最低验证loss选点。DeepSeek为原固定单轮。']];
summarySheet.getRange('A5:H5').values = [['系统','COMET','BLEU','chrF','所选步数','所选验证loss','训练条目','LoRA参数量']];
summarySheet.getRange('A5:H5').format = header;
summarySheet.getRange('A6:H8').values = [
  ['SFT rank8',summary.aggregate_metrics.COMET.control,summary.aggregate_metrics.BLEU.control,summary.aggregate_metrics.chrF.control,controlResult.selected_step,controlResult.selected_valid_loss,6928,controlResult.trainable_parameters],
  ['SFT rank16',summary.aggregate_metrics.COMET.candidate,summary.aggregate_metrics.BLEU.candidate,summary.aggregate_metrics.chrF.candidate,6928,result.selected_valid_loss,6928,result.trainable_parameters],
  ['DeepSeek 原单轮',summary.aggregate_metrics.COMET.deepseek,summary.aggregate_metrics.BLEU.deepseek,summary.aggregate_metrics.chrF.deepseek,null,null,null,null],
];
summarySheet.getRange('B6:B8').setNumberFormat('0.00000');
summarySheet.getRange('C6:D8').setNumberFormat('0.000');
summarySheet.getRange('F6:F8').setNumberFormat('0.00000');
summarySheet.getRange('G6:H8').setNumberFormat('#,##0');
summarySheet.getRange('A10:F10').values = [['配对差值','指标','均值差','95%下界','95%上界','重采样次数']];
summarySheet.getRange('A10:F10').format = header;
const intervalRows = [];
for (const [contrast,label] of [['candidate_minus_control','rank16 − rank8'],['candidate_minus_deepseek','rank16 − DeepSeek']]) {
  for (const metric of ['COMET','BLEU','chrF']) {
    const v = summary.contrasts[contrast][metric]; intervalRows.push([label,metric,v.delta,...v.paired_group_bootstrap_95_percent,2000]);
  }
}
summarySheet.getRange('A11:F16').values = intervalRows;
for (const [row, col, reference] of [[11,'B',6],[12,'C',6],[13,'D',6],[14,'B',8],[15,'C',8],[16,'D',8]])
  summarySheet.getRange(`C${row}`).formulas = [[`=${col}7-${col}${reference}`]];
summarySheet.getRange('C11:E16').setNumberFormat('0.00000');
summarySheet.getRange('A18').values = [['rank16相较rank8：COMET +0.00435、BLEU +0.266；BLEU与chrF区间跨零，未证实稳定提高。']];
summarySheet.getRange('A19').values = [['rank16仍略低于DeepSeek原单轮。COMET区间下界接近零，且本开发集被反复探索，未做多重校正。']];
summarySheet.getRange('A20').values = [['最终测试与挑战集未使用。分数接近不等于质量等价或已超过旗舰模型；人工语言评价仍待填写。']];
summarySheet.getRange('A22:D22').values = [['对照','COMET差','BLEU差','chrF差']];
summarySheet.getRange('A22:D22').format = header;
summarySheet.getRange('A23:A24').values = [['rank16 − rank8'],['rank16 − DeepSeek']];
summarySheet.getRange('B23:D24').formulas = [['=C11','=C12','=C13'],['=C14','=C15','=C16']];
summarySheet.getRange('B23:D24').setNumberFormat('0.00000');
function chart(sh,kind,ranges,title,start,end,format,zero=false) {
  const source = ranges.map(r => sh.getRange(r));
  const c = sh.charts.add(kind,source.length === 1 ? source[0] : source);
  c.title = title; c.titleTextStyle.typeface = font; c.titleTextStyle.fontSize = 13;
  c.hasLegend = c.series.items.length > 1;
  c.legend = {position:'bottom',textStyle:{typeface:font,fontSize:10}};
  c.xAxis = {axisType:'textAxis',tickLabelPosition:'low',textStyle:{typeface:font,fontSize:10}};
  c.yAxis = {numberFormatCode:format,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};
  c.series.items.forEach((s,i) => {s.fill = ['#2D5278','#CA8A2D'][i%2];});
  c.setPosition(start,end); return c;
}
chart(summarySheet,'bar',['A22:A24','B22:B24'],'COMET：rank16与两组对照的差值','A27','G44','0.000');
chart(summarySheet,'bar',['A22:A24','C22:C24'],'BLEU：rank16与两组对照的差值','G27','M44','0.0');
chart(summarySheet,'bar',['A22:A24','D22:D24'],'chrF：rank16与两组对照的差值','A46','G63','0.0');
summarySheet.getRange('A66:F66').values = [['检查点','rank8验证loss','rank16验证loss','差值','rank16权重来源','参考token数']];
summarySheet.getRange('A66:F66').format = header;
const controlChecks = new Map(controlResult.checkpoints.map(c => [c.step,c.loss]));
summarySheet.getRange('A67:F73').values = result.checkpoints.map(c => [c.step,controlChecks.get(c.step),c.loss,null,c.step<=2000?'继承原保存点':'恢复后更新',7236]);
summarySheet.getRange('D67:D73').formulas = result.checkpoints.map((c,i) => [`=C${i+67}-B${i+67}`]);
summarySheet.getRange('B67:D73').setNumberFormat('0.00000');
chart(summarySheet,'line',['A66:C73'],'全部七节点的验证loss','A76','M93','0.00');
summarySheet.getRange('A95').values = [['第2000步恢复原adapter和Adam。2001–2321的321步重算与原日志loss/梯度完全一致，有效步数不重复计入。']];
summarySheet.getRange('A96').values = [['来源：sft-v2-rank16-vs-rank8-20260924/summary.json、sft-v2-rank16-resumed-20260924。']];
summarySheet.getRange('A97').values = [['时间含继承前2000步与恢复后的更新记录，不能当成本轮墙钟时长或独立能耗测量。']];

training.getRange('A1').values = [['rank16逐步训练记录与完整曲线']];
training.getRange('A2').values = [['第1–2000步继承原记录，第2001–6928步来自恢复训练；第2001–2321步经过逐项重算核对。']];
training.getRange('A3').values = [['每行一次参数更新。曲线采用100步参考token加权窗口；窗口与累计量通过公式引用下方原记录。']];
training.getRange('A5:I5').values = [['步数','条目ID','训练loss','裁剪前梯度范数','更新秒数','序列token','监督token','Metal峰值GB','Metal活动GB']];
training.getRange('A5:I5').format = header;
training.getRange('A6:I6933').values = steps.map(s => [s.step,s.segment_id,s.loss,s.gradient_norm_before_clip,s.seconds,s.complete_tokens,s.supervised_tokens,s.peak_metal_gb,s.active_metal_gb]);
training.getRange('A6:I6933').format = {font:{name:font,size:11,color:'#293647'},rowHeight:23};
training.getRange('A:I').format.columnWidth = 14;
training.getRange('B:B').format.columnWidth = 29;
training.getRange('C6:E6933').setNumberFormat('0.00000');
training.getRange('H6:I6933').setNumberFormat('0.000');
training.tables.add('A5:I6933',true,'Rank16TrainingSteps');
training.freezePanes.freezeRows(5);
training.getRange('K5:P5').values = [['窗口末步','窗口加权loss','平均梯度范数','平均更新秒数','峰值GB','累计监督token']];
training.getRange('K5:P5').format = header;
training.getRange('K:P').format.columnWidth = 18;
training.getRange('K6:K75').values = plot.windows.map(w => [w.last_step]);
training.getRange('L6:P75').formulas = plot.windows.map(w => {
  const lo=w.first_step+5, hi=w.last_step+5;
  return [`=SUMPRODUCT(C${lo}:C${hi},G${lo}:G${hi})/SUM(G${lo}:G${hi})`, `=AVERAGE(D${lo}:D${hi})`, `=AVERAGE(E${lo}:E${hi})`, `=MAX(H${lo}:H${hi})`, `=SUM(G$6:G${hi})`];
});
training.getRange('L6:O75').setNumberFormat('0.00000');
training.getRange('P6:P75').setNumberFormat('#,##0');
for (const [column,title,start,end,format] of [
  ['L','训练loss：100步参考token加权','R5','AA22','0.00'],
  ['M','平均裁剪前梯度范数','R24','AA41','0.0'],
  ['N','平均更新秒数','R43','AA60','0.00'],
  ['O','进程Metal峰值GB','R62','AA79','0.0'],
  ['P','累计监督token','R81','AA98','#,##0'],
]) chart(training,'line',['K5:K75',`${column}5:${column}75`],title,start,end,format,true);

pairs.getRange('A1').values = [['同条目rank8、rank16与DeepSeek对照']];
pairs.getRange('A2').values = [['G列填写偏好系统，H列自由评价。完整原文与参考译文保留，分数在右侧，原主表J列不变。']];
pairs.getRange('A4:N4').values = [['序号','本地化键','英文原文','项目参考译文','SFT rank8','SFT rank16','偏好系统','我的评价','DeepSeek 原单轮','rank8 COMET','rank16 COMET','DeepSeek COMET','rank16减rank8','条目ID']];
pairs.getRange('A4:N4').format = header;
pairs.getRange('A5:N204').values = fullRows.map((r,i) => {
  const p=pairRows[i]; return [i+1,r.key,r.source,r.reference,p.control,p.candidate,null,null,p.deepseek,p.control_COMET,p.candidate_COMET,p.deepseek_COMET,null,r.segment_id];
});
pairs.getRange('M5:M204').formulas = fullRows.map((r,i) => [`=K${i+5}-J${i+5}`]);
pairs.getRange('A5:N204').format = {...body,rowHeight:120};
pairs.getRange('A:A').format.columnWidth = 7;
pairs.getRange('B:B').format.columnWidth = 28;
pairs.getRange('C:F').format.columnWidth = 38;
pairs.getRange('G:G').format.columnWidth = 16;
pairs.getRange('H:I').format.columnWidth = 38;
pairs.getRange('J:M').format.columnWidth = 15;
pairs.getRange('N:N').format.columnWidth = 30;
pairs.getRange('G5:H204').format.fill = '#FFF2CC';
pairs.getRange('G5:G204').dataValidation = {rule:{type:'list',values:['rank8','rank16','DeepSeek','并列','均需修改']}};
pairs.getRange('J5:M204').setNumberFormat('0.00000');
fullRows.forEach((r,i) => {
  const p=pairRows[i]; const values=[r.source,r.reference,p.control,p.candidate,p.deepseek];
  const lines=Math.max(...values.map(value => value.split('\n').reduce((n,line) => n+Math.max(1,Math.ceil([...line].reduce((w,c) => w+(c.codePointAt(0)>255?14:7),0)/266)),0)));
  pairs.getRange(`A${i+5}:N${i+5}`).format.rowHeight=Math.min(405,Math.max(120,lines*16+24));
});
pairs.tables.add('A4:N204',true,'Rank16TranslationReview');
pairs.freezePanes.freezeRows(4);
if (JSON.stringify(review.getRange('A4:AX204').values)!==JSON.stringify(previous) ||
    JSON.stringify(review.getRange('A4:AX204').formulas)!==JSON.stringify(previousFormulas)) throw new Error('Old reviewer values changed');
const scan = await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20},summary:'Rank16 formula scan'});
await fs.writeFile(path.join(queue,'rank16-workbook-formula-scan.ndjson'),scan.ndjson);
for (const [sheetName,range,file] of [
  ['逐条对照','AW4:AY7','rank16-main-after.png'], ['v2秩对照','A1:J20','rank16-summary-after.png'],
  ['v2秩对照','A27:M44','rank16-charts-after.png'],['v2秩对照','A46:G63','rank16-chrf-after.png'],
  ['v2秩对照','A66:M97','rank16-validation-after.png'],['v2秩训练','A1:I10','rank16-steps-after.png'],
  ['v2秩训练','K5:P12','rank16-windows-after.png'],['v2秩训练','R5:AA41','rank16-loss-gradient-after.png'],
  ['v2秩训练','R43:AA79','rank16-time-memory-after.png'],['v2秩训练','R81:AA98','rank16-tokens-after.png'],
  ['v2秩逐条','A1:I6','rank16-review-after.png'],['v2秩逐条','J4:N9','rank16-scores-after.png'],
]) {
  const image=await wb.render({sheetName,range,scale:1,format:'png'});
  await fs.writeFile(path.join(queue,file),new Uint8Array(await image.arrayBuffer()));
}
console.log(JSON.stringify({stage:'export_started',heap_gb:process.memoryUsage().heapUsed/1e9}));
await (await SpreadsheetFile.exportXlsx(wb)).save(staged);
if (digest(await fs.readFile(input))!==sourceHash) throw new Error('Workbook changed during staging');
const views=await preserveOriginalViews();
const receipt={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceHash,
  staged_sha256:digest(await fs.readFile(staged)),report_manifest_sha256:audit.report_manifest_sha256,
  paired_manifest_sha256:audit.paired_manifest_sha256,new_sheets:added,appended_columns:'AY',candidate_rows:200,
  manual_review_rows:200,new_manual_columns:['G','H'],preserved_manual_columns:['逐条对照!J','共享资料逐条!L:M'],
  preserved_original_views:views,chart_count:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)};
await write(receiptPath,receipt);console.log(JSON.stringify(receipt));
