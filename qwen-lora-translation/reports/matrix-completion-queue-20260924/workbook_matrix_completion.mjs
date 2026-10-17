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
const staged = path.join(folder, '.matrix-completion-staging.xlsx');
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
    `matrix-completion-${new Date().toISOString().replaceAll(':', '-')}.xlsx.bak`);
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
  process.argv.includes('--preview-staged') || process.argv.includes('--repair-chart-labels') ? staged : input));

if (process.argv.includes('--repair-chart-labels')) {
  const matrix = workbook.worksheets.getItem('共享资料矩阵');
  for (const chart of matrix.charts.items) chart.xAxis = {tickLabelPosition: 'low'};
  for (const [range, file] of [['A35:M53', 'charts-after.png'], ['A56:G74', 'lower-charts-after.png']]) {
    const image = await workbook.render({sheetName: matrix.name, range, scale: 1, format: 'png'});
    await fs.writeFile(path.join(queue, file), new Uint8Array(await image.arrayBuffer()));
  }
  await (await SpreadsheetFile.exportXlsx(workbook)).save(staged);
  await preserveOriginalViews();
  if (digest(await fs.readFile(input)) !== sourceHash) throw new Error('Original changed during chart repair');
  const receipt = await read(receiptPath);
  receipt.staged_sha256 = digest(await fs.readFile(staged));
  receipt.chart_label_repair = 'Category labels below plots; avoid overlap with negative bars';
  await write(receiptPath, receipt);
  console.log(JSON.stringify({status: 'STAGED_LABELS_REPAIRED', sha256: receipt.staged_sha256}));
  process.exit(0);
}

if (process.argv.includes('--preview-staged')) {
  for (const [range, file] of [['A35:L53', 'charts-after.png'], ['A56:L74', 'lower-charts-after.png']]) {
    const preview = await workbook.render({sheetName: '共享资料矩阵', range, scale: 1, format: 'png'});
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

const report = path.join(root, 'reports/shared-assets-valid-20260924');
const summary = await read(path.join(report, 'summary.json'));
const rows = await read(path.join(report, 'comparison.local.json'));
const audit = await read(path.join(queue, 'matrix-independent-audit.json'));
if (audit.status !== 'PASS' || audit.report_manifest_sha256 !== digest(await fs.readFile(path.join(report, 'analysis-manifest.json')))) {
  throw new Error('Independent full-output audit must pass before workbook staging');
}
const metrics = summary.splits.valid.aggregate_metrics;
const arms = [...'ABCDEF'];
const cells = arms.flatMap(a => [a + '0', a + '1']);
if (summary.scope !== 'EXPLORATORY_SAME_200_DEVELOPMENT_VALIDATION_NOT_FINAL_TEST' ||
    rows.length !== 200 || summary.splits.valid.groups !== 21 ||
    summary.splits.valid.COMET_common_coverage !== 200) throw new Error('Incomplete development comparison');
const names = workbook.worksheets.items.map(s => s.name);
const addedNames = ['共享资料矩阵', '共享资料逐条', '共享资料逐项评分'];
if (names.length !== 37 || addedNames.some(n => names.includes(n)) ||
    workbook.worksheets.items.reduce((n, s) => n + s.charts.items.length, 0) !== 85) {
  throw new Error('Unexpected source workbook generation; inspect before editing');
}
const review = workbook.worksheets.getItem('逐条对照');
const headerHeight = review.getRange('A4').format.rowHeight;
const prior = review.getRange('A4:AL204').values;
const priorFormulas = review.getRange('A4:AL204').formulas;
if (prior[0][9] !== '我的评价' || prior[0][10] !== '条目ID' ||
    review.getRange('AM4:AX204').values.flat().some(v => v !== null && v !== '')) {
  throw new Error('Human notes/IDs or append range changed');
}
const byId = new Map(rows.map(r => [r.segment_id, r]));
for (const old of prior.slice(1)) {
  const r = byId.get(old[10]);
  if (!r || r.source !== old[1] || r.reference !== old[2]) throw new Error('Reviewer source identity mismatch');
}
const font = 'Helvetica Neue';
const header = {fill: '#2D5278', font: {name: font, size: 11, bold: true, color: '#FFFFFF'},
  wrapText: true, verticalAlignment: 'center', rowHeight: 44};
const body = {font: {name: font, size: 11, color: '#293647'}, wrapText: true, verticalAlignment: 'top'};
const letters = number => {
  let value = '';
  for (; number; number = Math.floor((number - 1) / 26)) value = String.fromCharCode(65 + (number - 1) % 26) + value;
  return value;
};
const labels = {A: 'A 原版', B: 'B 初轮SFT', C: 'C SFT+GRPO', D: 'D GRPO+多样性', E: 'E DeepSeek', F: 'F 直接GRPO'};
cells.forEach((cell, index) => {
  const col = letters(39 + index);
  review.getRange(`${col}4:${col}204`).copyFrom(review.getRange('AL4:AL204'), 'all');
  review.getRange(`${col}4`).values = [[`${cell} ${labels[cell[0]]} ${cell[1] === '1' ? '共享资料' : '基础提示'}（09-24配对）`]];
  review.getRange(`${col}4`).format = {...header, rowHeight: headerHeight};
  review.getRange(`${col}5:${col}204`).values = prior.slice(1).map(r => [byId.get(r[10])[cell]]);
  review.getRange(`${col}5:${col}204`).format = body;
  review.getRange(`${col}:${col}`).format.columnWidth = 38;
});
const table = review.tables.items.find(t => t.name === 'TranslationReview');
if (!table) throw new Error('TranslationReview table missing');
const options = {style: table.style, showHeaders: table.showHeaders, showTotals: table.showTotals,
  showBandedColumns: table.showBandedColumns, showFilterButton: table.showFilterButton};
table.delete();
const widened = review.tables.add('A4:AX204', true, 'TranslationReview');
for (const [key, value] of Object.entries(options)) if (value !== undefined) widened[key] = value;
// Keep every original value including the old subtitle and all human notes.

const matrix = workbook.worksheets.add(addedNames[0]);
const narrow = workbook.worksheets.add(addedNames[1]);
const scored = workbook.worksheets.add(addedNames[2]);
for (const sheet of [matrix, narrow, scored]) {
  sheet.showGridLines = false;
  sheet.getRange('A1').format.font = {name: font, size: 17, bold: true};
}
matrix.getRange('A1:L80').format = {font: {name: font, size: 11, color: '#293647'}, rowHeight: 26};
matrix.getRange('A:L').format.columnWidth = 14;
matrix.getRange('A:A').format.columnWidth = 25;
matrix.getRange('A1').values = [['共享资料对照']];
matrix.getRange('A1').format.font = {name: font, size: 17, bold: true};
matrix.getRange('A2').values = [['同一200条开发验证；条件0为基础提示，条件1添加固定的17项术语和3条风格规则。']];
matrix.getRange('A3').values = [['C/D/F使用MetricX奖励GRPO。B为最初SFT；本轮DeepSeek同期配对，旧单轮和十轮记录保留。']];
matrix.getRange('A5:J5').values = [['系统', 'COMET 0', 'COMET 1', 'COMET差', 'BLEU 0', 'BLEU 1', 'BLEU差', 'chrF 0', 'chrF 1', 'chrF差']];
matrix.getRange('A5:J5').format = header;
matrix.getRange('A6:J11').values = arms.map(a => [labels[a], metrics.COMET[a+'0'], metrics.COMET[a+'1'], null,
  metrics.BLEU[a+'0'], metrics.BLEU[a+'1'], null, metrics.chrF[a+'0'], metrics.chrF[a+'1'], null]);
for (let i = 6; i <= 11; i++) for (const [dest, expression] of [['D', `C${i}-B${i}`], ['G', `F${i}-E${i}`], ['J', `I${i}-H${i}`]]) {
  matrix.getRange(`${dest}${i}`).formulas = [['=' + expression]];
}
matrix.getRange('B6:D11').setNumberFormat('0.00000');
matrix.getRange('E6:J11').setNumberFormat('0.000');
matrix.getRange('A13').values = [['资料条件1−基础条件0：按21个泄漏分组配对重采样2000次，95%描述区间；未多重校正。']];
matrix.getRange('A15:E15').values = [['系统', '指标', '分数差', '95%下界', '95%上界']];
matrix.getRange('A15:E15').format = header;
matrix.getRange('A16:E33').values = arms.flatMap(a => ['COMET', 'BLEU', 'chrF'].map(metric => {
  const c = summary.splits.valid.contrasts['shared_assets_' + a].metrics[metric];
  return [labels[a], metric, c.delta, ...c.paired_group_bootstrap_95_percent];
}));
matrix.getRange('C16:E33').setNumberFormat('0.00000');
matrix.getRange('G15:K15').values = [['系统', '资料条件', '空译文', '生成上限', '格式风险条目']];
matrix.getRange('G15:K15').format = header;
matrix.getRange('G16:K27').values = cells.map(cell => {
  const counts = summary.splits.valid.operational[cell];
  return [cell, Number(cell[1]), counts.empty, counts.length_caps, counts.format_risk_records];
});
matrix.getRange('G29').values = [['格式风险为脚本提示，须结合游戏语境复核。']];
matrix.getRange('A77').values = [['资料由原训练集归纳；不代表官方术语定案。术语与风格同时加入，不能分别归因。']];
matrix.getRange('A78').values = [['验证集已反复用于开发。最终测试/挑战集未使用；分数不替代人工评价。']];
matrix.getRange('A79').values = [['来源：reports/shared-assets-valid-20260924/summary.json、comparison.local.json；完整原文评分。']];
for (const [metric, ranges, start, end, format] of [
  ['COMET', ['A5:A11', 'D5:D11'], 'A35', 'G53', '0.000'],
  ['BLEU', ['A5:A11', 'G5:G11'], 'G35', 'M53', '0.0'],
  ['chrF', ['A5:A11', 'J5:J11'], 'A56', 'G74', '0.0'],
]) {
  const c = matrix.charts.add('bar', ranges.map(r => matrix.getRange(r)));
  c.title = metric + '：加入共享资料后的分数变化';
  c.hasLegend = false;
  c.titleTextStyle.typeface = font; c.titleTextStyle.fontSize = 13;
  c.xAxis = {axisType: 'textAxis', tickLabelPosition: 'low', textStyle: {typeface: font, fontSize: 10}};
  c.yAxis = {numberFormatCode: format, numberFormatSourceLinked: false, textStyle: {typeface: font, fontSize: 10}};
  c.series.items[0].fill = '#2D5278';
  c.setPosition(start, end);
}

narrow.getRange('A1').values = [['同条目六系统对照与人工评价']];
narrow.getRange('A2').values = [['每条原文分两行条件。L列填偏好系统，M列自由评价；原主表J列的历史评价完整保留。']];
narrow.getRange('A4:N4').values = [['序号', '本地化键', '资料条件', '英文原文', '项目参考译文',
  ...arms.map(a => labels[a]), '偏好系统', '我的评价', '条目ID']];
narrow.getRange('A4:N4').format = header;
const reviewRows = rows.flatMap((r, i) => [0, 1].map(condition => [i + 1, r.key, condition,
  r.source, r.reference, ...arms.map(a => r[a + condition]), null, null, r.segment_id]));
narrow.getRange('A5:N404').values = reviewRows;
narrow.getRange('A5:N404').format = {...body, rowHeight: 120};
narrow.getRange('A:C').format.columnWidth = 13;
narrow.getRange('B:B').format.columnWidth = 30;
narrow.getRange('D:K').format.columnWidth = 38;
narrow.getRange('L:L').format.columnWidth = 16;
narrow.getRange('M:M').format.columnWidth = 40;
narrow.getRange('N:N').format.columnWidth = 30;
narrow.getRange('L5:M404').format.fill = '#FFF5D6';
reviewRows.forEach((row, i) => {
  const lines = Math.max(...row.slice(3, 11).map(value => String(value).split('\n').reduce((n, line) =>
    n + Math.max(1, Math.ceil([...line].reduce((w, ch) => w + (ch.codePointAt(0) > 255 ? 14 : 7), 0) / 266)), 0)));
  narrow.getRange(`A${i+5}:N${i+5}`).format.rowHeight = Math.min(405, Math.max(120, lines * 16 + 24));
});
narrow.tables.add('A4:N404', true, 'SharedAssetsReview');
narrow.freezePanes.freezeRows(4);

scored.getRange('A1').values = [['共享资料逐项COMET原始分数']];
scored.getRange('A2').values = [['同一200条完整评分；只去除译文外围空白，全文不截断。']];
scored.getRange('A4:Q4').values = [['序号', '条目ID', '分组ID', '模块', '本地化键', ...cells]];
scored.getRange('A4:Q4').format = header;
scored.getRange('A5:Q204').values = rows.map((r, i) => [i+1, r.segment_id, r.group_id, r.module, r.key, ...cells.map(c => r[c+'_COMET'])]);
scored.getRange('A5:Q204').format = {font: {name: font, size: 11, color: '#293647'}, rowHeight: 26};
scored.getRange('B:E').format.columnWidth = 29;
scored.getRange('F:Q').format.columnWidth = 13;
scored.getRange('F5:Q204').setNumberFormat('0.00000');
scored.tables.add('A4:Q204', true, 'SharedAssetsScores');
scored.freezePanes.freezeRows(4);

if (JSON.stringify(review.getRange('A4:AL204').values) !== JSON.stringify(prior) ||
    JSON.stringify(review.getRange('A4:AL204').formulas) !== JSON.stringify(priorFormulas)) throw new Error('Old reviewer cells changed');
const scan = await workbook.inspect({kind: 'match', searchTerm: '#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',
  options: {useRegex: true, maxResults: 30}, summary: 'Shared-assets formula scan'});
await fs.writeFile(path.join(queue, 'workbook-formula-scan.ndjson'), scan.ndjson);
for (const [sheetName, range, file] of [
  ['逐条对照', 'AL4:AP7', 'review-after.png'], ['共享资料矩阵', 'A1:K13', 'matrix-after.png'],
  ['共享资料矩阵', 'A15:K33', 'intervals-after.png'], ['共享资料矩阵', 'A35:M53', 'charts-after.png'],
  ['共享资料矩阵', 'A56:G74', 'lower-charts-after.png'],
  ['共享资料逐条', 'A1:N6', 'narrow-after.png'], ['共享资料逐项评分', 'A1:Q8', 'scores-after.png'],
]) {
  const preview = await workbook.render({sheetName, range, scale: 1, format: 'png'});
  await fs.writeFile(path.join(queue, file), new Uint8Array(await preview.arrayBuffer()));
}
console.log(JSON.stringify({stage: 'export_started', heap_gb: process.memoryUsage().heapUsed / 1e9}));
await (await SpreadsheetFile.exportXlsx(workbook)).save(staged);
if (digest(await fs.readFile(input)) !== sourceHash) throw new Error('Workbook changed during staging');
const preservedViews = await preserveOriginalViews();
const receipt = {status: 'STAGED', staged_utc: new Date().toISOString(), prior_sha256: sourceHash,
  staged_sha256: digest(await fs.readFile(staged)), report_manifest_sha256: digest(await fs.readFile(path.join(report, 'analysis-manifest.json'))),
  new_sheets: addedNames, appended_columns: 'AM:AX', candidate_rows: 2400, manual_review_rows: 400,
  preserved_manual_column: 'J', preserved_original_views: preservedViews,
  chart_count: workbook.worksheets.items.reduce((n, s) => n + s.charts.items.length, 0)};
await write(receiptPath, receipt);
console.log(JSON.stringify(receipt));
