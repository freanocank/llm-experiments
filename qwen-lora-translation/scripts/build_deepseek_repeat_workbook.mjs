import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const root = process.cwd();
const sourceDir = path.join(root, 'reports/deepseek-repeat-scores-20260923');
const outputDir = path.join(root, 'reports/deepseek-repeat-workbook-20260923/outputs/export-04');
const file = path.join(outputDir, 'DeepSeek十轮译文对照.xlsx');
const read = async (p) => JSON.parse(await fs.readFile(p, 'utf8'));
const hash = async (p) => crypto.createHash('sha256').update(await fs.readFile(p)).digest('hex');

const summary = await read(path.join(sourceDir, 'summary.json'));
const local = await read(path.join(root, 'reports/sft-expanded-expanded_depth32-20260923/comparison.local.json'));
const rounds = await Promise.all(Array.from({length: 10}, (_, i) =>
  read(path.join(sourceDir, `round-${String(i + 1).padStart(2, '0')}-scores.local.json`))));
if (local.length !== 200 || rounds.some(r => r.length !== 200) || summary.new_complete_rounds !== 10) {
  throw new Error('Expected 200 local records and 10 complete 200-row rounds');
}
for (let j = 0; j < 200; j++) {
  const a = local[j];
  for (const r of rounds) {
    const b = r[j];
    if (a.segment_id !== b.segment_id || a.source !== b.source || a.reference !== b.reference ||
        a.deepseek !== b.original_deepseek || !b.new_deepseek || !Number.isFinite(b.new_COMET)) {
      throw new Error(`Record mismatch at index ${j}`);
    }
  }
}

const wb = Workbook.create();
const overview = wb.worksheets.add('十轮结果');
const detail = wb.worksheets.add('逐条译文');
const navy = '#244261', blue = '#DCEAF5', gold = '#FFF0C7', body = '#243142';
const font = 'Helvetica Neue';

overview.showGridLines = false;
overview.getRange('A1').values = [['DeepSeek Flash 十轮复测']];
overview.getRange('A1').format.font = {name: font, size: 16, bold: true, color: navy};
overview.getRange('A2').values = [['同一组200条开发验证文本；每轮独立翻译、独立整集评分。原始一轮另列。']];
overview.getRange('A2').format.font = {name: font, size: 10, italic: true, color: '#65778A'};
overview.getRange('A4:F4').values = [['系统／轮次','COMET','BLEU','chrF','相对本地 COMET','相对本地 BLEU']];
overview.getRange('A4:F4').format = {fill: navy, font: {name: font, size: 10, bold: true, color: '#FFFFFF'}};
const lc = 0.8422539111971855, lb = 44.66732754436033, lf = 54.70882924903879;
const original = summary.original_round_retained_separately;
const data = [
  ['本地Qwen：rank8／全32层', lc, lb, lf, 0, 0],
  ['DeepSeek原始一轮', original.COMET, original.BLEU, original.chrF,
   original.COMET - lc, original.BLEU - lb],
  ...summary.per_round.map(r => [`DeepSeek复测${String(r.round).padStart(2,'0')}`,r.COMET,r.BLEU,r.chrF,
    r.COMET-lc,r.BLEU-lb]),
  ['10轮均值', ...['COMET','BLEU','chrF'].map(k => summary.ten_round_statistics[k].mean),
    summary.ten_round_statistics.COMET.mean-lc, summary.ten_round_statistics.BLEU.mean-lb],
  ['10轮样本标准差', ...['COMET','BLEU','chrF'].map(k => summary.ten_round_statistics[k].sample_sd), null, null],
];
overview.getRange('A5:F18').values = data;
overview.getRange('A5:F18').format.font = {name: font, size: 10, color: body};
overview.getRange('A17:F17').format.fill = blue;
overview.getRange('A17:F17').format.font = {name: font, size: 10, bold: true, color: navy};
overview.getRange('B5:B18').setNumberFormat('0.000000');
overview.getRange('C5:D18').setNumberFormat('0.000');
overview.getRange('E5:E18').setNumberFormat('+0.000000;-0.000000;0.000000');
overview.getRange('F5:F18').setNumberFormat('+0.000;-0.000;0.000');
overview.getRange('A1:A34').format.columnWidth = 27;
overview.getRange('B1:F34').format.columnWidth = 18;
overview.getRange('G1:G34').format.columnWidth = 3;
overview.getRange('H1:P34').format.columnWidth = 11;
overview.getRange('A20').values = [['这里的10轮是同一开发集上的API输出波动，不是10个独立测试集。']];
overview.getRange('A21').values = [['项目参考译文：https://paratranz.cn/projects/5600；最终test/challenge未参与。']];
overview.getRange('A22').values = [['英文原文：本地Elder Kings 2 Mod；模型译文：本地Qwen与DeepSeek API响应。']];
overview.getRange('A20:A22').format.font = {name: font, size: 10, color: '#65778A'};
overview.getRange('A23:C23').values = [['复测轮次','COMET高于本地','BLEU高于本地']];
overview.getRange('A23:C23').format = {fill: navy, font: {name: font, size: 10, bold: true, color:'#FFFFFF'}};
overview.getRange('A24:C33').values = summary.per_round.map(r => [r.round, r.COMET-lc, r.BLEU-lb]);
overview.getRange('B24:B33').setNumberFormat('0.000000');
overview.getRange('C24:C33').setNumberFormat('0.000');
const c1 = overview.charts.add('line', overview.getRange('A23:B33'));
c1.title = '各轮 COMET 相对本地差值';
c1.titleTextStyle.typeface = font;
c1.titleTextStyle.fontSize = 12;
c1.hasLegend = false;
c1.xAxis = {axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};
c1.yAxis = {numberFormatCode:'0.000',numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};
c1.setPosition('H4','P17');
const c2 = overview.charts.add('line', [overview.getRange('A23:A33'),overview.getRange('C23:C33')]);
c2.title = '各轮 BLEU 相对本地差值';
c2.titleTextStyle.typeface = font;
c2.titleTextStyle.fontSize = 12;
c2.hasLegend = false;
c2.xAxis = {axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};
c2.yAxis = {numberFormatCode:'0.0',numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};
c2.setPosition('H19','P32');

detail.showGridLines = false;
detail.getRange('A1').values = [['逐条译文']];
detail.getRange('A1').format.font = {name: font, size:16, bold:true, color:navy};
detail.getRange('A2').values = [['同一原文／项目参考／本地模型／DeepSeek原轮与新增10轮；黄色两列可填写人工评价。']];
detail.getRange('A2').format.font = {name:font,size:10,italic:true,color:'#65778A'};
const headers = ['条目ID','原始键','英文原文','项目参考译文','人工首选系统','人工评语／问题','本地Qwen全32层rank8','DeepSeek原轮',
  ...Array.from({length:10},(_,i)=>`DeepSeek复测${String(i+1).padStart(2,'0')}`)];
detail.getRange('A5:R5').values = [headers];
detail.getRange('A5:R5').format = {fill:navy,font:{name:font,size:10,bold:true,color:'#FFFFFF'},wrapText:true,rowHeight:32};
detail.getRange('A6:R205').values = local.map((a,j) => [a.segment_id,a.key,a.source,a.reference,null,null,
  a.expanded_depth32,a.deepseek,...rounds.map(r=>r[j].new_deepseek)]);
detail.getRange('A6:R205').format.font = {name:font,size:10,color:body};
detail.getRange('A6:R205').format.wrapText = true;
detail.getRange('A6:R205').format.verticalAlignment = 'top';
for (let j = 0; j < 200; j++) {
  const texts = [local[j].source,local[j].reference,local[j].expanded_depth32,local[j].deepseek,
    ...rounds.map(r=>r[j].new_deepseek)];
  const neededLines = Math.max(...texts.map(t =>
    String(t).split('\n').reduce((sum,line)=>sum + Math.max(1,Math.ceil(Array.from(line).reduce((n,ch)=>n + (/[^\u0000-\u00ff]/.test(ch) ? 2 : 1),0)/55)),0)));
  detail.getRange(`A${j+6}:R${j+6}`).format.rowHeight = Math.max(42,Math.min(190,neededLines*17+10));
}
detail.getRange('A1:A205').format.columnWidth = 27;
detail.getRange('B1:B205').format.columnWidth = 30;
detail.getRange('C1:C205').format.columnWidth = 54;
detail.getRange('D1:D205').format.columnWidth = 50;
detail.getRange('E1:E205').format.columnWidth = 24;
detail.getRange('F1:F205').format.columnWidth = 50;
detail.getRange('G1:R205').format.columnWidth = 50;
detail.freezePanes.freezeRows(5);
detail.freezePanes.freezeColumns(4);
const table = detail.tables.add('A5:R205',true,'TranslationRepeats');
table.showBandedColumns = false;
table.showFilterButton = true;
detail.getRange('E6:F205').format.fill = gold;

const overviewCheck = await wb.inspect({kind:'table',range:'十轮结果!A4:F18',include:'values,formulas',tableMaxRows:15,tableMaxCols:6,maxChars:3000});
const detailCheck = await wb.inspect({kind:'table',range:'逐条译文!A5:J8',include:'values,formulas',tableMaxRows:4,tableMaxCols:10,maxChars:3000});
const errors = await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:300},summary:'final formula error scan',maxChars:1500});
await fs.mkdir(outputDir,{recursive:true});
try {
  const oldReceipt = await read(path.join(outputDir,'build-receipt.json'));
  if (oldReceipt.sha256 !== await hash(file)) throw new Error('Workbook changed after prior export');
} catch (error) {
  if (error.code !== 'ENOENT') throw error;
}
for (const [name,options] of [
  ['overview.png',{sheetName:'十轮结果',range:'A1:P34',scale:1,format:'png'}],
  ['detail-left.png',{sheetName:'逐条译文',range:'A1:J9',scale:1,format:'png'}],
  ['detail-right.png',{sheetName:'逐条译文',range:'O5:R9',scale:1,format:'png'}],
]) {
  const preview = await wb.render(options);
  await fs.writeFile(path.join(outputDir,name),new Uint8Array(await preview.arrayBuffer()));
}
const output = await SpreadsheetFile.exportXlsx(wb);
await output.save(file);
const receipt = {
  workbook:path.relative(root,file),sha256:await hash(file),
  source_summary_sha256:await hash(path.join(sourceDir,'summary.json')),
  source_local_sha256:await hash(path.join(root,'reports/sft-expanded-expanded_depth32-20260923/comparison.local.json')),
  source_round_sha256:await Promise.all(Array.from({length:10},(_,i)=>hash(path.join(sourceDir,`round-${String(i+1).padStart(2,'0')}-scores.local.json`)))),
  sheets:2,rounds:10,records:200,review_columns:['E','F'],
  overview_inspect:overviewCheck.ndjson,detail_inspect:detailCheck.ndjson,error_inspect:errors.ndjson,
};
await fs.writeFile(path.join(outputDir,'build-receipt.json'),JSON.stringify(receipt,null,2)+'\n');
console.log(JSON.stringify({workbook:file,sha256:receipt.sha256,sheets:2,records:200,charts:2}));
