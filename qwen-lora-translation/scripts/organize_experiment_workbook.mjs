import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';

const [sourcePath, metaPath, outputPath, previewDir] = process.argv.slice(2);
if (!sourcePath || !metaPath || !outputPath || !previewDir) throw new Error('Missing paths');
const meta = JSON.parse(await fs.readFile(metaPath, 'utf8'));
const sourceBytes = await fs.readFile(sourcePath);
const sha = crypto.createHash('sha256').update(sourceBytes).digest('hex');
if (sha !== meta.source_sha256) throw new Error('Source snapshot changed');
const wb = await SpreadsheetFile.importXlsx(await FileBlob.load(sourcePath));
const originalNames = wb.worksheets.items.map(s => s.name);
if (originalNames.length !== 31 || originalNames.some((n, i) => n !== meta.sheets[i].name) ||
    wb.worksheets.items.reduce((n, s) => n + s.charts.items.length, 0) !== 80) {
  throw new Error('Unexpected workbook contents');
}

const font = 'Helvetica Neue';
const ink = '#263445';
const muted = '#607185';
const navy = '#2D5278';
const border = '#DCE4EC';
const palette = {
  navigation: '#34495E', review: '#B8792B', design: '#7A8490',
  base: '#2D5278', epochs: '#466C9B', params: '#597FAE',
  grpo: '#755B9B', expanded: '#3E826D',
};
const light = {
  navigation: '#E9EFF4', review: '#FFF1D9', design: '#EEF0F2',
  base: '#EAF0F6', epochs: '#EAF0F9', params: '#EAF1FB',
  grpo: '#F0EBF6', expanded: '#E6F2EC',
};
const orderedSource = [
  '逐条对照','评测明细','实验矩阵','记录与来源',
  '评测汇总','训练曲线','训练明细',
  '纯SFT轮数矩阵','多轮SFT训练明细',
  'SFT参数矩阵','SFT参数训练明细',
  'GRPO检查点','GRPO训练明细','GRPO D矩阵','GRPO D训练明细','GRPO F矩阵','GRPO F训练明细',
  '扩大SFT矩阵','扩大SFT训练明细','扩大SFT续训矩阵','扩大SFT低学习率',
  '扩大SFT rank16','扩大SFT rank16明细','扩大SFT高学习率','扩大SFT高学习率明细',
  '扩大SFT全32层','扩大SFT全32层明细','扩大SFT全32层rank16',
  '扩大SFT全32层rank16明细','扩大SFT语料v2','扩大SFT语料v2明细',
];
if (orderedSource.length !== originalNames.length ||
    orderedSource.some(n => !originalNames.includes(n))) throw new Error('Sheet grouping incomplete');

function category(name) {
  if (['实验总览','实验与图表目录','译文索引'].includes(name)) return 'navigation';
  if (['逐条对照','评测明细'].includes(name)) return 'review';
  if (['实验矩阵','记录与来源'].includes(name)) return 'design';
  if (name.startsWith('GRPO')) return 'grpo';
  if (name.startsWith('扩大SFT')) return 'expanded';
  if (name.startsWith('纯SFT') || name.startsWith('多轮SFT')) return 'epochs';
  if (name.startsWith('SFT参数')) return 'params';
  return 'base';
}
function categoryLabel(key) {
  return ({navigation:'阅读入口',review:'译文与评价',design:'设计与来源',base:'基础SFT',
    epochs:'SFT轮数',params:'SFT参数',grpo:'GRPO',expanded:'扩大语料SFT'})[key];
}
function baseSheet(sheet, range, widths) {
  sheet.showGridLines = false;
  sheet.getRange(range).format = {font:{name:font,size:11,color:ink},rowHeight:25};
  for (const [col, width] of Object.entries(widths)) sheet.getRange(`${col}:${col}`).format.columnWidth = width;
  sheet.getRange('A1').format.font = {name:font,size:17,bold:true,color:ink};
  sheet.getRange('A2').format.font = {name:font,size:10,color:muted};
}
function section(sheet, row, label, endCol='J', key='navigation') {
  sheet.getRange(`A${row}:${endCol}${row}`).format = {
    fill:light[key],font:{name:font,size:12,bold:true,color:palette[key]},rowHeight:31,
    borders:{bottom:{style:'thin',color:border}},
  };
  sheet.getRange(`A${row}`).values = [[label]];
}
function header(sheet, row, labels) {
  const end = String.fromCharCode(64 + labels.length);
  sheet.getRange(`A${row}:${end}${row}`).values = [labels];
  sheet.getRange(`A${row}:${end}${row}`).format = {
    fill:navy,font:{name:font,size:10,bold:true,color:'#FFFFFF'},
    rowHeight:34,wrapText:true,verticalAlignment:'center',
  };
}

const review = wb.worksheets.getItem('逐条对照');
const reviewCells = review.getRange('J5:J204').values.map(r => r[0]);
const reviewHeaders = new Map(meta.translations.map(x => [x.col,x.header]));
const bands = [
  ['D','F','基础对照','base'],['G','I','SFT轮数','epochs'],
  ['J','N','人工评价与条目','review'],['O','Q','SFT参数','params'],
  ['R','U','GRPO C','grpo'],['V','W','扩大SFT起点','expanded'],
  ['X','AA','GRPO D','grpo'],['AB','AB','扩大SFT低学习率','expanded'],
  ['AC','AF','GRPO F','grpo'],['AG','AK','扩大SFT其他配置','expanded'],
];
for (const [start,end,label,key] of bands) {
  review.getRange(`${start}3:${end}3`).format = {
    fill:light[key],font:{name:font,size:10,bold:true,color:palette[key]},rowHeight:25,
  };
  review.getRange(`${start}3`).values = [[label]];
}

const overview = wb.worksheets.add('实验总览');
baseSheet(overview,'A1:J51',{A:29,B:34,C:14,D:13,E:13,F:14,G:26,H:15,I:27,J:11});
overview.getRange('A1').values = [['实验总览']];
overview.getRange('A2').values = [['同一200条开发验证文本；各组按实验条件分开阅读，数值链接至原结果页。']];
overview.getRange('A3').values = [['COMET、BLEU、chrF 越高越好；MetricX 越低越好。验证集参与选点，最终 test / challenge 尚未评分。']];
overview.getRange('A3').format.font = {name:font,size:10,color:muted};
overview.getRange('H1:J1').values = [['阅读入口','图表目录','译文索引']];
overview.getRange('H1:J1').format.font = {name:font,size:10,bold:true,color:palette.navigation};
const labels = ['系统 / 配置','相对变化','COMET','BLEU','chrF','MetricX ↓','选点或口径','译文列','结果页','打开'];
const groups = [
  {start:5, title:'小语料 SFT：轮数与参数', key:'base', rows:[
    ['A 原版','未训练基线','评测汇总',['B5','B6','B7'],null,'固定基线','D','评测汇总'],
    ['B SFT 第1轮','1,006条 × 1轮','纯SFT轮数矩阵',['E5','F5','G5'],null,'按验证loss选中','E','纯SFT轮数矩阵'],
    ['B2 SFT 第2轮','相同数据 × 2轮','纯SFT轮数矩阵',['E6','F6','G6'],null,'未选','G','纯SFT轮数矩阵'],
    ['B3 SFT 第3轮','相同数据 × 3轮','纯SFT轮数矩阵',['E7','F7','G7'],null,'未选','H','纯SFT轮数矩阵'],
    ['B4 SFT 第4轮','相同数据 × 4轮','纯SFT轮数矩阵',['E8','F8','G8'],null,'未选','I','纯SFT轮数矩阵'],
    ['rank16','rank 8 → 16','SFT参数矩阵',['F6','G6','H6'],null,'1,006步','O','SFT参数矩阵'],
    ['lr 5e-6','学习率 1e-5 → 5e-6','SFT参数矩阵',['F7','G7','H7'],null,'1,006步','P','SFT参数矩阵'],
    ['rank16 + lr 5e-6','同时改变 rank 与学习率','SFT参数矩阵',['F8','G8','H8'],null,'追加第四格','Q','SFT参数矩阵'],
    ['E DeepSeek Flash','API 原单轮对照','评测汇总',['D5','D6','D7'],null,'固定API对照','F','评测汇总'],
  ]},
  {start:19,title:'GRPO：分别从 B 或 A 初始化',key:'grpo',rows:[
    ['B 原SFT','C / D 初始化','GRPO检查点',['D6','E6','F6'],null,'原SFT对照','E','GRPO检查点'],
    ['A 原版','F 初始化','GRPO检查点',['D5','E5','F5'],null,'未训练基座','D','GRPO检查点'],
    ['C 所选500组','从 B 开始；多样性权重0','GRPO检查点',['D8','E8','F8'],'G8','按MetricX选中','S','GRPO检查点'],
    ['D 所选1003组','从 B 开始；多样性权重0.2','GRPO D矩阵',['D9','E9','F9'],'G9','按MetricX选中','AA','GRPO D矩阵'],
    ['F 所选1003组','从 A 直接GRPO','GRPO F矩阵',['D10','E10','F10'],'G10','按MetricX选中','AF','GRPO F矩阵'],
    ['E DeepSeek Flash','API 原单轮对照','评测汇总',['D5','D6','D7'],null,'固定API对照','F','评测汇总'],
  ]},
  {start:30,title:'扩大语料 SFT：配置与语料对照',key:'expanded',rows:[
    ['fresh','基座；6,463条；rank8 / 16层','扩大SFT矩阵',['I9','J9','K9'],null,'所选6463步','V','扩大SFT矩阵'],
    ['continue','从小语料适配器续训','扩大SFT矩阵',['I11','J11','K11'],null,'所选6463步','W','扩大SFT续训矩阵'],
    ['低学习率','fresh 的 lr 减半','扩大SFT低学习率',['B6','C6','D6'],null,'所选6463步','AB','扩大SFT低学习率'],
    ['rank16','fresh 的 rank 8 → 16','扩大SFT rank16',['B6','C6','D6'],null,'所选6463步','AG','扩大SFT rank16'],
    ['高学习率','fresh 的 lr 5e-6 → 1e-5','扩大SFT高学习率',['B6','C6','D6'],null,'所选6463步','AH','扩大SFT高学习率'],
    ['全32层 rank8','fresh 的覆盖层数16 → 32','扩大SFT全32层',['B6','C6','D6'],null,'所选6463步','AI','扩大SFT全32层'],
    ['全32层 rank16','在全32层上改 rank','扩大SFT全32层rank16',['B6','C6','D6'],null,'所选6463步','AJ','扩大SFT全32层rank16'],
    ['语料 v2','全32层 rank8；6,463 → 6,928条','扩大SFT语料v2',['B6','C6','D6'],null,'所选6928步','AK','扩大SFT语料v2'],
    ['E DeepSeek Flash','API 原单轮对照','扩大SFT语料v2',['B7','C7','D7'],null,'固定API对照','F','扩大SFT语料v2'],
    ['DeepSeek 另十轮均值','相同200条另十次API生成','扩大SFT语料v2',['B8','C8','D8'],null,'均值无配对区间','—','扩大SFT语料v2'],
  ]},
];
for (const group of groups) {
  section(overview,group.start,group.title,'J',group.key);
  header(overview,group.start+1,labels);
  const start = group.start+2;
  for (const [i,r] of group.rows.entries()) {
    const row = start+i;
    const [name,change,scoreSheet,refs,metricx,note,col,resultSheet] = r;
    overview.getRange(`A${row}:J${row}`).values = [[name,change,null,null,null,null,note,col,resultSheet,null]];
    for (let j=0;j<3;j++) overview.getRange(`${'CDE'[j]}${row}`).formulas = [[`='${scoreSheet}'!${refs[j]}`]];
    if (metricx) overview.getRange(`F${row}`).formulas = [[`='${scoreSheet}'!${metricx}`]];
    overview.getRange(`J${row}`).values = [['打开']];
  }
  const last = start+group.rows.length-1;
  overview.getRange(`A${start}:J${last}`).format.rowHeight = 29;
  overview.getRange(`C${start}:C${last}`).setNumberFormat('0.00000');
  overview.getRange(`D${start}:F${last}`).setNumberFormat('0.000');
  overview.getRange(`J${start}:J${last}`).format.font = {name:font,size:11,color:'#2465A0'};
  overview.getRange(`A${start}:J${last}`).format.borders = {insideHorizontal:{style:'thin',color:border}};
}
overview.getRange('A17').values = [['轮数与参数是开发集探索；参数组有配对区间，详见各结果页。']];
overview.getRange('A28').values = [['C、D、F 的初始化和奖励不同；训练奖励、MetricX、译文质量各有单独口径。']];
overview.getRange('A43').values = [['扩大语料改变了训练样本和步数；仅同条件配置对照可归因于单项改动。']];
section(overview,45,'阅读路径','J','navigation');
overview.getRange('A46:B49').values = [
  ['逐句看译文','进入“译文索引”，按实验找到列号，再打开原句和人工评价。'],
  ['看指标与图','先看上方结果，再从“实验与图表目录”按实验和指标打开原生图。'],
  ['追溯训练数据','在目录里找对应“训练明细”；数值是原记录，不能代替译文评价。'],
  ['查方法与来源','“实验矩阵”是初版设计快照，后续完成状态以各结果页为准。'],
];
overview.getRange('A46:B49').format.rowHeight = 30;
overview.getRange('B46:B49').format.columnWidth = 50;
overview.getRange('A51').values = [['所有分数为开发集记录；人工评价 J5:J204 保留原样。']];
overview.freezePanes.freezeRows(4);

const catalog = wb.worksheets.add('实验与图表目录');
baseSheet(catalog,'A1:G125',{A:19,B:28,C:24,D:51,E:26,F:15,G:17});
catalog.getRange('A1').values = [['实验与图表目录']];
catalog.getRange('A2').values = [['按实验类型排列工作表和80张原生图；点击“打开”跳转到相应位置。']];
catalog.getRange('A3').values = [['结果页包含指标与图表；训练明细是逐步日志；设计与来源页保留原有记录口径。']];
catalog.getRange('A3').format.font = {name:font,size:10,color:muted};
section(catalog,4,'工作表目录','F','navigation');
header(catalog,5,['类别','工作表','用途','图表数','范围','打开']);
const info = new Map(meta.sheets.map(s => [s.name,s]));
for (const [i,name] of orderedSource.entries()) {
  const row = 6+i, item=info.get(name), key=category(name);
  const role = name==='逐条对照'?'逐句译文与人工评价':name==='评测明细'?'逐句自动指标':
    name==='实验矩阵'?'原始实验设计':name==='记录与来源'?'方法与数据来源':
    name.includes('明细')?'训练明细':item.charts.length?'结果与图表':'汇总';
  catalog.getRange(`A${row}:G${row}`).values = [[categoryLabel(key),name,role,item.charts.length,`${item.rows}行 × ${item.cols}列`,null,'']];
  catalog.getRange(`F${row}`).values = [['打开']];
}
catalog.getRange('A6:G36').format.rowHeight = 26;
catalog.getRange('F6:F36').format.font = {name:font,size:11,color:'#2465A0'};
catalog.getRange('A6:G36').format.borders = {insideHorizontal:{style:'thin',color:border}};
section(catalog,39,'图表目录','G','navigation');
header(catalog,40,['类别','结果页','指标类型','图表标题','图表位置','打开','类型']);
let chartRow = 41;
function chartType(title) {
  if (/COMET|BLEU|chrF/.test(title)) return '译文质量';
  if (/验证.*loss|验证loss/.test(title)) return '验证损失';
  if (/训练.*loss|训练loss/.test(title)) return '训练损失';
  if (/MetricX|奖励/.test(title)) return '奖励与评分';
  if (/耗时|秒/.test(title)) return '训练耗时';
  if (/梯度/.test(title)) return '梯度';
  if (/Metal|内存/.test(title)) return '内存';
  return '训练检查';
}
function colLetter(n) {let x=n,s=''; while(x){x--;s=String.fromCharCode(65+x%26)+s;x=Math.floor(x/26);} return s;}
for (const name of orderedSource) {
  const item=info.get(name), key=category(name);
  for (const chart of item.charts) {
    const addr=`${colLetter(chart.anchor.col)}${chart.anchor.row}`;
    catalog.getRange(`A${chartRow}:G${chartRow}`).values = [[categoryLabel(key),name,chartType(chart.title),chart.title,addr,null,chart.type.replace('Chart','')]];
    catalog.getRange(`F${chartRow}`).values = [['打开']];
    chartRow++;
  }
}
if (chartRow !== 121) throw new Error(`Chart index count ${chartRow-41}`);
catalog.getRange('A41:G120').format.rowHeight = 28;
catalog.getRange('D41:D120').format.wrapText = true;
catalog.getRange('F41:F120').format.font = {name:font,size:11,color:'#2465A0'};
catalog.getRange('A41:G120').format.borders = {insideHorizontal:{style:'thin',color:border}};
catalog.tables.add('A40:G120',true,'ExperimentChartCatalog');
catalog.freezePanes.freezeRows(5);

const translation = wb.worksheets.add('译文索引');
baseSheet(translation,'A1:G38',{A:21,B:50,C:12,D:22,E:27,F:13,G:28});
translation.getRange('A1').values = [['译文索引']];
translation.getRange('A2').values = [['同一200条开发验证文本；每个模型列均回到“逐条对照”的原始记录。']];
translation.getRange('A3').values = [['J列“我的评价”保留原样；中途检查点与所选检查点分开列示。']];
translation.getRange('A3').format.font = {name:font,size:10,color:muted};
header(translation,4,['实验类别','译文列原名','列号','节点状态','结果页','打开译文','备注']);
const translationGroups = [
  ['基础对照',['D','E','F'],'评测汇总'],
  ['SFT轮数',['G','H','I'],'纯SFT轮数矩阵'],
  ['SFT参数',['O','P','Q'],'SFT参数矩阵'],
  ['GRPO C',['R','S','T','U'],'GRPO检查点'],
  ['GRPO D',['X','Y','Z','AA'],'GRPO D矩阵'],
  ['GRPO F',['AC','AD','AE','AF'],'GRPO F矩阵'],
  ['扩大语料SFT',['V','W','AB','AG','AH','AI','AJ','AK'],null],
];
const expandedPages={V:'扩大SFT矩阵',W:'扩大SFT续训矩阵',AB:'扩大SFT低学习率',
  AG:'扩大SFT rank16',AH:'扩大SFT高学习率',AI:'扩大SFT全32层',
  AJ:'扩大SFT全32层rank16',AK:'扩大SFT语料v2'};
let trow=5;
for (const [group,cols,page] of translationGroups) {
  for (const col of cols) {
    const title=reviewHeaders.get(col);
    if (!title) throw new Error(`Missing translation column ${col}`);
    const state=/未选|中途/.test(title)?'中途 / 未选':/所选|最终/.test(title)?'所选':
      col==='D'?'未训练':col==='F'?'API对照':'训练对照';
    const result=page??expandedPages[col];
    translation.getRange(`A${trow}:G${trow}`).values = [[group,title,col,state,result,null,
      col==='F'?'原单轮API输出':'同一200条开发集']];
    translation.getRange(`F${trow}`).values = [['打开']];
    trow++;
  }
}
if (trow !== 34) throw new Error(`Translation index count ${trow-5}`);
translation.getRange('A5:G33').format.rowHeight=29;
translation.getRange('F5:F33').format.font = {name:font,size:11,color:'#2465A0'};
translation.getRange('A5:G33').format.borders = {insideHorizontal:{style:'thin',color:border}};
translation.tables.add('A4:G33',true,'TranslationColumnCatalog');
translation.freezePanes.freezeRows(4);
translation.getRange('A36').values = [['人工评价：逐条对照!J5:J204；条目ID：K列。']];
translation.getRange('A37').values = [['最终 test 300条与 challenge 100条不在本表中。']];

for (const sheet of wb.worksheets.items) sheet.tabColor = palette[category(sheet.name)];
if (JSON.stringify(review.getRange('J5:J204').values.map(r=>r[0])) !== JSON.stringify(reviewCells)) {
  throw new Error('Reviewer evaluation cells changed');
}
for (const [name,range] of [['实验总览','A1:J16'],['实验与图表目录','A1:G12'],['译文索引','A1:G12']]) {
  const check=await wb.inspect({kind:'table',range:`'${name}'!${range}`,include:'values,formulas',tableMaxRows:17,tableMaxCols:10,maxChars:3500});
  console.log(`INSPECT ${name}`,check.ndjson.slice(0,3500));
}
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',
  options:{useRegex:true,maxResults:100},summary:'final formula error scan',maxChars:3000});
console.log('ERROR_SCAN',errors.ndjson.slice(0,3000));
await fs.mkdir(previewDir,{recursive:true});
for (const [name,range,file] of [
  ['实验总览','A1:J17','overview-top.png'],['实验总览','A19:J44','overview-bottom.png'],
  ['实验与图表目录','A1:G17','catalog-top.png'],['实验与图表目录','A39:G56','catalog-charts.png'],
  ['译文索引','A1:G18','translation-index.png'],
]) {
  const blob=await wb.render({sheetName:name,range,scale:1.5,format:'png'});
  await fs.writeFile(path.join(previewDir,file),new Uint8Array(await blob.arrayBuffer()));
}
await fs.mkdir(path.dirname(outputPath),{recursive:true});
const output=await SpreadsheetFile.exportXlsx(wb);
await output.save(outputPath);
console.log(JSON.stringify({output:outputPath,source_sha256:sha,sheets:wb.worksheets.items.length,
  charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),new_sheets:['实验总览','实验与图表目录','译文索引']}));
