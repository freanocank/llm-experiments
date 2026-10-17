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
const staged = path.join(folder, '.luna-selection-staging.xlsx');
const receiptPath = path.join(queue, 'workbook-update-receipt.json');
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
  const verification = await read(path.join(queue, 'workbook-preservation-check.json'));
  if (receipt.status !== 'STAGED' || verification.status !== 'PASS' ||
      digest(await fs.readFile(input)) !== receipt.prior_sha256 ||
      digest(await fs.readFile(staged)) !== receipt.staged_sha256 ||
      verification.source_sha256 !== receipt.prior_sha256 ||
      verification.staged_sha256 !== receipt.staged_sha256) {
    throw new Error('Workbook changed or preservation check failed; no overwrite');
  }
  const backup = path.join(folder, '.backups',
    `luna-selection-${new Date().toISOString().replaceAll(':', '-')}.xlsx.bak`);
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
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(
  process.argv.includes('--preview-staged') ? staged : input));

if (process.argv.includes('--preview-staged')) {
  for (const [range, file] of [['A50:N89', 'lower-charts-after.png'],
      ['A92:N94', 'source-notes-after.png']]) {
    const preview = await workbook.render({sheetName: 'Luna筛选矩阵', range, scale: 1, format: 'png'});
    await fs.writeFile(path.join(queue, file), new Uint8Array(await preview.arrayBuffer()));
  }
  console.log(JSON.stringify({status: 'SAVED_STAGE_RENDERED', staged_sha256: digest(await fs.readFile(staged))}));
  process.exit(0);
}

if (process.argv.includes('--inspect')) {
  const sheet = workbook.worksheets.getItem('逐条对照');
  const headers = sheet.getRange('A4:AZ4').values[0];
  const first = sheet.getRange('A5:AZ5').values[0];
  const preview = await workbook.render({sheetName: '逐条对照', range: 'A1:J8', scale: 1, format: 'png'});
  await fs.writeFile(path.join(queue, 'workbook-before.png'), new Uint8Array(await preview.arrayBuffer()));
  const result = {sheetNames: workbook.worksheets.items.map(s => s.name),
    reviewColumns: headers.map((value, index) => ({index: index + 1, value, first: first[index]}))
      .filter(x => x.value !== null && x.value !== ''),
    chartCount: workbook.worksheets.items.reduce((n, s) => n + s.charts.items.length, 0)};
  console.log(JSON.stringify(result));
  process.exit(0);
}

if (!process.argv.includes('--stage')) throw new Error('Use --inspect, --stage or --commit');

const report = path.join(root, 'reports/sft-luna-selection-20260923');
const summary = await read(path.join(report, 'summary.json'));
const rows = await read(path.join(report, 'comparison.local.json'));
const steps = await read(path.join(report, 'training_steps.json'));
const tenPath = path.join(root, 'reports/deepseek-repeat-scores-20260923/summary.json');
const ten = await read(tenPath);
const result = summary.candidate_result;
if (summary.status !== 'COMPLETE' || summary.records !== 200 || summary.groups !== 21 ||
    summary.changed_training_position_count !== 20 || rows.length !== 200 || steps.length !== 6928 ||
    result.steps !== 6928 || result.translations !== 200 || result.caps !== 0 || result.empty !== 0 ||
    ten.new_complete_rounds !== 10 || ten.records_per_round !== 200 ||
    new Set(rows.map(r => r.segment_id)).size !== 200 ||
    steps.some((r, i) => r.step !== i + 1)) {
  throw new Error('Training, generation, or analysis is incomplete');
}
const names = workbook.worksheets.items.map(s => s.name);
const addedNames = ['Luna筛选矩阵', 'Luna筛选逐条评分', 'Luna筛选训练明细'];
if (names.length !== 34 || addedNames.some(n => names.includes(n)) ||
    workbook.worksheets.items.reduce((n, s) => n + s.charts.items.length, 0) !== 80) {
  throw new Error('Unexpected source workbook generation');
}
const review = workbook.worksheets.getItem('逐条对照');
const reviewHeaderHeight = review.getRange('A4').format.rowHeight;
const prior = review.getRange('A4:AK204').values;
const priorFormulas = review.getRange('A4:AK204').formulas;
if (prior[0][9] !== '我的评价' || prior[0][10] !== '条目ID' ||
    prior[0][36] !== '扩大SFT语料v2（所选6928步）' ||
    review.getRange('AL4:AL204').values.flat().some(v => v !== null && v !== '')) {
  throw new Error('Reviewer layout or append column changed');
}
const byId = new Map(rows.map(r => [r.segment_id, r]));
for (const old of prior.slice(1)) {
  const data = byId.get(old[10]);
  if (!data || old[1] !== data.source || old[2] !== data.reference ||
      old[5] !== data.deepseek || old[36] !== data.expanded_depth32_lore_ui) {
    throw new Error('Reviewer row or matched control differs: ' + old[10]);
  }
}
const priorHash = sourceHash;
// Compare every original cell and chart independently after export. Avoid
// duplicating all 34 worksheets into JS value/formula matrices in memory.
const font = 'Helvetica Neue';
const header = {fill: '#2D5278', font: {name: font, size: 11, bold: true, color: '#FFFFFF'},
  wrapText: true, verticalAlignment: 'center', rowHeight: 40};
const body = {font: {name: font, size: 11, color: '#293647'},
  wrapText: true, verticalAlignment: 'top'};

// Keep the existing row order and J-column human notes. The new model follows the v2 control.
review.getRange('AL4:AL204').copyFrom(review.getRange('AK4:AK204'), 'all');
review.getRange('AL4').values = [['Luna筛选SFT（所选步数' + result.selected_step + '）']];
review.getRange('AL5:AL204').values = prior.slice(1).map(r => [byId.get(r[10]).luna_selection_only]);
review.getRange('AL4').format = {...header, rowHeight: reviewHeaderHeight};
review.getRange('AL5:AL204').format = body;
review.getRange('AL:AL').format.columnWidth = 38;
const reviewTable = review.tables.items.find(t => t.name === 'TranslationReview');
if (!reviewTable) throw new Error('TranslationReview table missing');
const tableOptions = {style: reviewTable.style, showHeaders: reviewTable.showHeaders,
  showTotals: reviewTable.showTotals, showBandedColumns: reviewTable.showBandedColumns,
  showFilterButton: reviewTable.showFilterButton};
reviewTable.delete();
const widened = review.tables.add('A4:AL204', true, 'TranslationReview');
for (const [key, value] of Object.entries(tableOptions)) if (value !== undefined) widened[key] = value;
review.getRange('A2').values = [['同一200条开发验证文本；J列可填写人工评价。AK列为同配置v2，AL列为20条等量替换后的译文。']];
for (let row = 5; row <= 204; row++) {
  const cell = review.getRange(`AL${row}`);
  const value = String(cell.values[0][0] ?? '');
  const lines = value.split('\n').reduce((count, line) => count +
    Math.max(1, Math.ceil([...line].reduce((width, ch) => width +
      (ch.codePointAt(0) > 255 ? 14 : 7), 0) / 266)), 0);
  cell.format.rowHeight = Math.max(cell.format.rowHeight ?? 0, Math.min(405, lines * 16 + 24));
}

const matrix = workbook.worksheets.add(addedNames[0]);
matrix.showGridLines = false;
matrix.getRange('A1:N115').format = {font: {name: font, size: 11, color: '#293647'}, rowHeight: 25};
matrix.getRange('A:N').format.columnWidth = 14;
matrix.getRange('A:A').format.columnWidth = 28;
matrix.getRange('A1').values = [['Luna 选择式 SFT']];
matrix.getRange('A1').format.font = {name: font, size: 17, bold: true};
matrix.getRange('A2').values = [['6928条真实项目文本；只替换20条同模块样本。与v2同基座、rank8、全32层、5e-6、batch1。']];
matrix.getRange('A3').values = [['200条开发验证，反复用于试验选择；人工评价请填“逐条对照”J列或“Luna筛选逐条评分”末两列。']];
matrix.getRange('A5:D5').values = [['系统', 'COMET', 'BLEU', 'chrF']];
matrix.getRange('A5:D5').format = header;
const metrics = summary.aggregate_metrics;
matrix.getRange('A6:D9').values = [
  ['v2 同配置 SFT', metrics.COMET.expanded_depth32_lore_ui,
    metrics.BLEU.expanded_depth32_lore_ui, metrics.chrF.expanded_depth32_lore_ui],
  ['Luna 筛选 SFT', metrics.COMET.luna_selection_only,
    metrics.BLEU.luna_selection_only, metrics.chrF.luna_selection_only],
  ['DeepSeek Flash 原单轮', metrics.COMET.deepseek,
    metrics.BLEU.deepseek, metrics.chrF.deepseek],
  ['DeepSeek Flash 另十轮均值', ten.ten_round_statistics.COMET.mean,
    ten.ten_round_statistics.BLEU.mean, ten.ten_round_statistics.chrF.mean],
];
matrix.getRange('A6:D9').format = {...body, rowHeight: 32};
matrix.getRange('B6:B9').setNumberFormat('0.00000');
matrix.getRange('C6:D9').setNumberFormat('0.000');
matrix.getRange('A10:J10').values = [['Luna−对照', 'COMET差', '95%下界', '95%上界',
  'BLEU差', '95%下界', '95%上界', 'chrF差', '95%下界', '95%上界']];
matrix.getRange('A10:J10').format = header;
for (const [line, arm, other] of [[11, 'expanded_depth32_lore_ui', 6], [12, 'deepseek', 8]]) {
  const c = summary.contrasts['luna_selection_only_minus_' + arm];
  matrix.getRange(`A${line}:J${line}`).values = [[arm === 'deepseek' ? 'DeepSeek' : 'v2 同配置',
    null, ...c.COMET.paired_group_bootstrap_95_percent,
    null, ...c.BLEU.paired_group_bootstrap_95_percent,
    null, ...c.chrF.paired_group_bootstrap_95_percent]];
  for (const [dest, source] of [['B', 'B'], ['E', 'C'], ['H', 'D']]) {
    matrix.getRange(`${dest}${line}`).formulas = [[`=${source}7-${source}${other}`]];
  }
}
matrix.getRange('B11:D12').setNumberFormat('0.00000');
matrix.getRange('E11:J12').setNumberFormat('0.000');
matrix.getRange('A14:D15').values = [
  ['21组配对95%区间', '重采样2000次', '仅原单轮对照', '十轮均值单列'],
  ['验证loss用于选点', '完整200条评分', '开发集探索', '区间跨0，未证明提升'],
];
matrix.getRange('A14:D15').format = {...body, rowHeight: 36};
matrix.getRange('A17:D17').values = [['步数', 'v2验证loss', 'Luna验证loss', '说明']];
matrix.getRange('A17:D17').format = header;
const checkpointRows = [{step: 0, loss: result.baseline_valid_loss}, ...result.checkpoints];
const controlPoints = [{step: 0, loss: summary.control_result.baseline_valid_loss},
  ...summary.control_result.checkpoints];
if (checkpointRows.length !== 8 || controlPoints.length !== 8 ||
    checkpointRows.some((p, i) => p.step !== controlPoints[i].step)) {
  throw new Error('Validation checkpoint schedule differs');
}
matrix.getRange('A18:D25').values = checkpointRows.map((p, i) => [p.step,
  controlPoints[i].loss, p.loss,
  p.step === 0 ? '初始，不参与选点' : p.step === result.selected_step ? 'Luna所选' : '未选']);
matrix.getRange('B18:C25').setNumberFormat('0.00000');
matrix.getRange('D:D').format.columnWidth = 24;
matrix.getRange('F17:I17').values = [['运行记录', '数值', '运行记录', '数值']];
matrix.getRange('F17:I17').format = header;
matrix.getRange('F18:I22').values = [
  ['监督token', result.supervised_tokens_seen, '训练token加权loss', result.training_token_weighted_loss],
  ['所选步数', result.selected_step, '训练总步数', result.steps],
  ['训练更新秒数', result.training_update_seconds, '训练Metal峰值GB', result.peak_training_metal_gb],
  ['空译文', result.empty, '达到生成上限', result.caps],
  ['替换条数', summary.changed_training_position_count, '200条验证译文', result.translations],
];
matrix.getRange('F:F').format.columnWidth = 24;
matrix.getRange('H:H').format.columnWidth = 24;
matrix.getRange('G18:G22').setNumberFormat('#,##0');
matrix.getRange('G20').setNumberFormat('0.00');
matrix.getRange('I18').setNumberFormat('0.00000');
matrix.getRange('I19:I22').setNumberFormat('#,##0');
matrix.getRange('I20').setNumberFormat('0.000');
matrix.getRange('A27:D27').values = [['训练图每100步汇总', '末窗口28步', '时间/内存为运行记录', '非独立能效基准']];
matrix.getRange('A27:D27').format = {...body, rowHeight: 36};
matrix.getRange('A92').values = [['评分来源：reports/sft-luna-selection-20260923/summary.json']];
matrix.getRange('A93').values = [['原始训练明细：同目录 training_steps.json；完整生成与逐条分数：comparison.local.json']];
matrix.getRange('A94').values = [['仅20条模型引导替换；未使用模型改译，模型判断未经项目专家认证。最终test/challenge未参与。']];

const detail = workbook.worksheets.add(addedNames[2]);
detail.showGridLines = false;
detail.getRange('A1').values = [['Luna 筛选 SFT 完整训练记录']];
detail.getRange('A1').format.font = {name: font, size: 17, bold: true};
detail.getRange('A2').values = [['6928步原始逐步日志；loss仅对应每条参考译文的监督token。']];
detail.getRange('A4:J4').values = [['系统', '步数', '条目ID', '训练loss', '裁剪前梯度范数',
  '每步秒数', '完整token', '监督token', 'Metal峰值GB', 'Metal活动GB']];
detail.getRange('A4:J4').format = header;
detail.getRange('A5:J6932').values = steps.map(s => ['Luna筛选SFT', s.step, s.segment_id,
  s.loss, s.gradient_norm_before_clip, s.seconds, s.complete_tokens,
  s.supervised_tokens, s.peak_metal_gb, s.active_metal_gb]);
detail.getRange('A5:J6932').format = {font: {name: font, size: 11, color: '#293647'}, rowHeight: 24};
detail.getRange('A:A').format.columnWidth = 19;
detail.getRange('C:C').format.columnWidth = 32;
detail.getRange('D5:F6932').setNumberFormat('0.00000');
detail.getRange('I5:J6932').setNumberFormat('0.000');
detail.tables.add('A4:J6932', true, 'LunaSelectionSFTSteps');
detail.freezePanes.freezeRows(4);

matrix.getRange('P4:U4').values = [['结束步数', '训练token加权loss', '梯度范数均值',
  '秒／步', 'Metal峰值GB', '窗口步数']];
const windows = [];
for (let start = 0; start < steps.length; start += 100) {
  const segment = steps.slice(start, start + 100);
  const tokens = segment.reduce((n, s) => n + s.supervised_tokens, 0);
  windows.push([segment.at(-1).step,
    segment.reduce((n, s) => n + s.loss * s.supervised_tokens, 0) / tokens,
    segment.reduce((n, s) => n + s.gradient_norm_before_clip, 0) / segment.length,
    segment.reduce((n, s) => n + s.seconds, 0) / segment.length,
    Math.max(...segment.map(s => s.peak_metal_gb)), segment.length]);
}
if (windows.length !== 70 || windows.at(-1)[5] !== 28) throw new Error('Unexpected training windows');
matrix.getRange('P5:U74').formulas = windows.map((_, i) => {
  const first = i * 100 + 5;
  const last = Math.min((i + 1) * 100 + 4, steps.length + 4);
  const r = column => `'${addedNames[2]}'!${column}${first}:${column}${last}`;
  return [`='${addedNames[2]}'!B${last}`,
    `=SUMPRODUCT(${r('D')},${r('H')})/SUM(${r('H')})`,
    `=AVERAGE(${r('E')})`, `=AVERAGE(${r('F')})`,
    `=MAX(${r('I')})`, `=COUNT(${r('B')})`];
});
matrix.getRange('Q5:T74').setNumberFormat('0.000');
const chart = (source, title, start, end, format) => {
  const c = matrix.charts.add('line', source);
  c.title = title;
  c.titleTextStyle.typeface = font;
  c.titleTextStyle.fontSize = 13;
  c.hasLegend = title.startsWith('验证loss');
  c.xAxis = {axisType: 'textAxis', textStyle: {typeface: font, fontSize: 10}};
  c.yAxis = {numberFormatCode: format, numberFormatSourceLinked: false,
    textStyle: {typeface: font, fontSize: 10}};
  c.setPosition(start, end);
};
chart([matrix.getRange('A17:A25'), matrix.getRange('B17:B25'),
  matrix.getRange('C17:C25')], '验证loss：v2与Luna', 'A29', 'G47', '0.00');
chart([matrix.getRange('P4:P74'), matrix.getRange('Q4:Q74')],
  '训练loss：100步加权', 'H29', 'N47', '0.00');
chart([matrix.getRange('P4:P74'), matrix.getRange('R4:R74')],
  '梯度范数：100步均值', 'A50', 'G68', '0.0');
chart([matrix.getRange('P4:P74'), matrix.getRange('S4:S74')],
  '每步秒数：100步均值', 'H50', 'N68', '0.0');
chart([matrix.getRange('P4:P74'), matrix.getRange('T4:T74')],
  'Metal峰值GB：100步窗口', 'A71', 'G89', '0.0');

const narrow = workbook.worksheets.add(addedNames[1]);
narrow.showGridLines = false;
narrow.getRange('A1').values = [['Luna 筛选逐条对照']];
narrow.getRange('A1').format.font = {name: font, size: 17, bold: true};
narrow.getRange('A2').values = [['同一200条开发验证文本。最后两列可直接填写人工结论和理由；原宽表J列仍可继续使用。']];
narrow.getRange('A4:M4').values = [['序号', '游戏Key', '英文原文', '项目参考译文',
  'v2同配置SFT', 'Luna筛选SFT', 'DeepSeek Flash', 'v2 COMET', 'Luna COMET',
  'DeepSeek COMET', 'Luna−v2 COMET', '人工评价', '评价理由']];
narrow.getRange('A4:M4').format = header;
narrow.getRange('A5:M204').values = rows.map((r, i) => [i + 1, r.key, r.source,
  r.reference, r.expanded_depth32_lore_ui, r.luna_selection_only, r.deepseek,
  r.expanded_depth32_lore_ui_COMET, r.luna_selection_only_COMET,
  r.deepseek_COMET, null, null, null]);
narrow.getRange('A5:M204').format = {...body, rowHeight: 75};
narrow.getRange('K5:K204').formulas = rows.map((_, i) => [`=I${i + 5}-H${i + 5}`]);
narrow.getRange('H5:K204').setNumberFormat('0.00000');
narrow.getRange('L5:M204').format.fill = '#FFF2CC';
for (const [col, width] of [['A', 7], ['B', 31], ['C', 45], ['D', 36],
  ['E', 36], ['F', 36], ['G', 36], ['H', 13], ['I', 13], ['J', 13],
  ['K', 15], ['L', 21], ['M', 40]]) {
  narrow.getRange(`${col}:${col}`).format.columnWidth = width;
}
for (let i = 0; i < rows.length; i++) {
  const r = rows[i];
  const lineCounts = [r.source, r.reference, r.expanded_depth32_lore_ui,
    r.luna_selection_only, r.deepseek].map(value => String(value).split('\n').reduce(
    (count, line) => count + Math.max(1, Math.ceil([...line].reduce((width, ch) =>
      width + (ch.codePointAt(0) > 255 ? 14 : 7), 0) / 260)), 0));
  narrow.getRange(`A${i + 5}:M${i + 5}`).format.rowHeight =
    Math.min(405, Math.max(75, Math.max(...lineCounts) * 16 + 24));
}
narrow.tables.add('A4:M204', true, 'LunaSelectionReview');
narrow.freezePanes.freezeRows(4);

if (JSON.stringify(review.getRange('A4:AK204').values) !== JSON.stringify(prior) ||
    JSON.stringify(review.getRange('A4:AK204').formulas) !== JSON.stringify(priorFormulas)) {
  throw new Error('Existing reviewer rows or formulas changed');
}
const scan = await workbook.inspect({kind: 'match',
  searchTerm: '#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',
  options: {useRegex: true, maxResults: 30}, summary: 'Luna selection formula scan'});
await fs.writeFile(path.join(queue, 'workbook-formula-scan.ndjson'), scan.ndjson);
const inspection = await workbook.inspect({kind: 'table', range: `${addedNames[0]}!A5:J12`,
  include: 'values,formulas', tableMaxRows: 8, tableMaxCols: 10, maxChars: 4000});
await fs.writeFile(path.join(queue, 'workbook-matrix-inspection.ndjson'), inspection.ndjson);
for (const [name, range, file] of [
  ['逐条对照', 'AJ4:AL8', 'review-after.png'],
  [addedNames[0], 'A1:N27', 'matrix-after.png'],
  [addedNames[0], 'A29:N47', 'charts-after.png'],
  [addedNames[1], 'A1:M8', 'narrow-after.png'],
  [addedNames[2], 'A1:J8', 'detail-after.png'],
]) {
  const blob = await workbook.render({sheetName: name, range, scale: 1, format: 'png'});
  await fs.writeFile(path.join(queue, file), new Uint8Array(await blob.arrayBuffer()));
}
console.log(JSON.stringify({stage: 'export_started', heap_gb: process.memoryUsage().heapUsed / 1e9}));
await (await SpreadsheetFile.exportXlsx(workbook)).save(staged);
if (digest(await fs.readFile(input)) !== priorHash) throw new Error('Workbook changed during staging');
const preservedViews = await preserveOriginalViews();
if (digest(await fs.readFile(input)) !== priorHash) throw new Error('Workbook changed during view preservation');
const receipt = {status: 'STAGED', staged_utc: new Date().toISOString(),
  prior_sha256: priorHash, staged_sha256: digest(await fs.readFile(staged)),
  report_manifest_sha256: digest(await fs.readFile(path.join(report, 'analysis-manifest.json'))),
  deepseek_ten_summary_sha256: digest(await fs.readFile(tenPath)),
  append_column: 'AL', new_sheets: workbook.worksheets.items.slice(names.length).map(s => s.name),
  candidate_rows: 200, training_steps: 6928,
  preserved_manual_column: 'J', preserved_original_views: preservedViews,
  chart_count: workbook.worksheets.items.reduce((n, s) => n + s.charts.items.length, 0)};
await write(receiptPath, receipt);
console.log(JSON.stringify(receipt));
