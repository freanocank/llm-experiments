import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {Workbook, SpreadsheetFile, FileBlob} from '@oai/artifact-tool';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const out=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const target=path.join(out,'实验记录与译文评价.xlsx');
try{await fs.access(target);if(!process.argv.includes('--qa-rebuild'))throw new Error('Workbook already exists. Preserve reviewer annotations; do not rebuild over it.');const prior=await SpreadsheetFile.importXlsx(await FileBlob.load(target));if(prior.worksheets.getItem('逐条对照').getRange('G5:G204').values.some(r=>r[0]!==null&&r[0]!==''))throw new Error('Reviewer notes exist. Refusing to rebuild.');}
catch(e){if(e.code!=='ENOENT')throw e;}
const read=async p=>JSON.parse(await fs.readFile(path.join(root,p),'utf8'));
const jsonl=async p=>(await fs.readFile(path.join(root,p),'utf8')).trim().split('\n').map(JSON.parse);
const rows=await read('reports/validation-2026-09-22-v2/comparison.local.json');
const summary=await read('reports/validation-2026-09-22-v2/summary.json');
const train=await jsonl('runs/2026-09-22_sft_01/logs/train_steps.jsonl');
const trained=await read('runs/2026-09-22_sft_01/outputs/result.json');
if(rows.length!==200||new Set(rows.map(r=>r.segment_id)).size!==200||train.length!==1006)throw new Error('Unexpected source records');
const wb=Workbook.create();
const names=['逐条对照','评测汇总','训练曲线','训练明细','评测明细','实验矩阵','记录与来源'];
const sheets=Object.fromEntries(names.map(n=>[n,wb.worksheets.add(n)]));
const font='Helvetica Neue'; // Installed system font; CJK uses the system fallback.
const ink='#293647',blue='#2D5278',amber='#FFF1CE',grey='#617284';
function range(s,a){return sheets[s].getRange(a);}
function base(name,last){const s=sheets[name];s.showGridLines=false;const r=s.getRange(last);r.format.font={name:font,size:11,color:ink};r.format.rowHeight=23;r.format.verticalAlignment='top';}
function title(name,text,note){range(name,'A1').values=[[text]];range(name,'A1').format.font={name:font,size:17,bold:true,color:ink};range(name,'A1').format.rowHeight=29;range(name,'A2').values=[[note]];range(name,'A2').format.font={name:font,size:10,color:grey};range(name,'A2').format.rowHeight=25;}
function header(name,a){const r=range(name,a);r.format.fill=blue;r.format.font={name:font,size:11,bold:true,color:'#FFFFFF'};r.format.rowHeight=31;r.format.verticalAlignment='center';r.format.wrapText=true;}
function widths(name,items){for(const [col,w]of Object.entries(items))range(name,`${col}:${col}`).format.columnWidth=w;}
function table(name,address,id){const t=sheets[name].tables.add(address,true,id);t.showFilterButton=true;return t;}
function chart(name,type,cols,address,titleText,format='0.00'){
  const s=sheets[name],ch=s.charts.add(type,cols.map(c=>s.getRange(c)));
  ch.title=titleText;ch.titleTextStyle.typeface=font;ch.titleTextStyle.fontSize=14;
  ch.hasLegend=cols.length>2;
  ch.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:11}};
  ch.yAxis={numberFormatCode:format,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:11}};
  if(ch.hasLegend)ch.legend={position:'bottom',textStyle:{typeface:font,fontSize:11}};
  ch.setPosition(...address);
  ch.series.items.forEach((series,i)=>{series.fill=['#617A91','#236A64','#AA7843'][i%3];});
  return ch;
}

base('逐条对照','A1:K204');
title('逐条对照','翻译对照与我的评价','验证集 200 条；黄色“我的评价”可直接填写并保存。分数另见“评测明细”。');
widths('逐条对照',{A:6,B:48,C:38,D:38,E:38,F:38,G:48,H:31,I:40,J:24,K:15});
range('逐条对照','A4:K4').values=[['序号','英文原文','项目参考译文','A 原版','B SFT','E DeepSeek Flash','我的评价','条目ID','游戏Key','文本类型','预选100条']];
range('逐条对照','A5:K204').values=rows.map((r,i)=>[i+1,r.source,r.reference,r.base,r.sft,r.deepseek,null,r.segment_id,r.key,r.module,r.random_review_sample?'是':'否']);
range('逐条对照','B5:J204').format.wrapText=true;
range('逐条对照','G5:G204').format.fill=amber;
range('逐条对照','G4').format.fill='#805A21';
table('逐条对照','A4:K204','TranslationReview');header('逐条对照','A4:K4');range('逐条对照','G4').format.fill='#805A21';
// Size rows to the actual multilingual texts, with Excel's maximum row height respected.
function lines(text,width){const capacity=width*7;let total=0;for(const line of text.split('\n')){let length=0;for(const char of line)length+=char.codePointAt(0)>255?14:7;total+=Math.max(1,Math.ceil(length/capacity));}return total;}
rows.forEach((r,i)=>{const n=Math.max(lines(r.source,48),...['reference','base','sft','deepseek'].map(k=>lines(r[k],38)));range('逐条对照',`A${i+5}:K${i+5}`).format.rowHeight=Math.min(405,Math.max(60,n*16+24));});
sheets['逐条对照'].freezePanes.freezeRows(4);
sheets['逐条对照'].tabColor='#805A21';

base('评测汇总','A1:N54');title('评测汇总','三组验证集指标','200 条，21 个泄漏分组；验证集参与了 checkpoint 选择，以下属于开发阶段对照。');
widths('评测汇总',{A:18,B:16,C:16,D:19,E:19,F:19,G:3,H:17,I:17,J:17,K:17,L:17,M:17,N:17});
range('评测汇总','A4:F7').values=[['指标','A 原版','B SFT','E DeepSeek','B−A','B−E'],...['COMET','BLEU','chrF'].map(k=>[k,summary.metrics[k].base,summary.metrics[k].sft,summary.metrics[k].deepseek,null,null])];header('评测汇总','A4:F4');
range('评测汇总','E5:F7').formulas=[5,6,7].map(r=>[`=C${r}-B${r}`,`=C${r}-D${r}`]);
range('评测汇总','B5:F5').setNumberFormat('0.0000');range('评测汇总','B6:F7').setNumberFormat('0.00');
range('评测汇总','A10:D10').values=[['系统','COMET','BLEU','chrF']];
range('评测汇总','A11:D13').formulas=[['="A 原版"','=B5','=B6','=B7'],['="B SFT"','=C5','=C6','=C7'],['="E DeepSeek"','=D5','=D6','=D7']];header('评测汇总','A10:D10');
range('评测汇总','B11:B13').setNumberFormat('0.0000');range('评测汇总','C11:D13').setNumberFormat('0.00');
range('评测汇总','A14:D14').values=[['零点参考',0,0,0]];
range('评测汇总','A15').values=[['“零点参考”仅用于让柱状图从 0 开始，不是额外模型结果。']];range('评测汇总','A15').format.font={name:font,size:10,color:grey};
chart('评测汇总','bar',['A10:A14','B10:B14'],['A17','G32'],'COMET','0.00');
chart('评测汇总','bar',['A10:A14','C10:C14','D10:D14'],['H17','O32'],'BLEU 与 chrF（0–100）','0');
range('评测汇总','A34:E34').values=[['对照','指标','差值','95% 区间下界','95% 区间上界']];header('评测汇总','A34:E34');
const contrasts=[];for(const [key,label]of [['sft_minus_base','B−A'],['sft_minus_deepseek','B−E']])for(const metric of ['COMET','BLEU','chrF']){const x=summary.contrasts[key][metric];contrasts.push([label,metric,x.delta,...x.paired_group_bootstrap_95_percent]);}
range('评测汇总','A35:E40').values=contrasts;range('评测汇总','C35:E40').setNumberFormat('0.0000');
range('评测汇总','A43').values=[['区间：按泄漏组配对重采样 2,000 次，seed 42；每次重算 corpus BLEU / chrF。']];
range('评测汇总','A45').values=[['COMET 不是正确率；BLEU 是语料级分数，不能平均逐句 BLEU 替代。']];
range('评测汇总','A47').values=[['SFT 相对原版 COMET：106 条升、80 条降、14 条相同。这不是人工胜率。']];
range('评测汇总','A49').values=[['当前未包含 C / D / F 的 GRPO 结果；最终 test 300 条与 challenge 100 条尚未生成。']];

base('训练明细','A1:K1010');title('训练明细','SFT 每步记录','1,006 次更新；数值来自原始训练日志，Metal 内存不等于全机内存或能耗。');
widths('训练明细',{A:10,B:32,C:15,D:20,E:17,F:17,G:18,H:20,I:20,J:22,K:24});
range('训练明细','A4:K4').values=[['步数','条目ID','训练loss','裁剪前梯度范数','步耗时（秒）','完整token数','监督token数','峰值Metal（GB）','当前Metal（GB）','累计步耗时（秒）','累计监督token数']];header('训练明细','A4:K4');range('训练明细','A4:K4').format.rowHeight=44;
range('训练明细','A5:I1010').values=train.map(t=>[t.step,t.segment_id,t.loss,t.gradient_norm_before_clip,t.seconds,t.complete_tokens,t.supervised_tokens,t.peak_metal_gb,t.active_metal_gb]);
range('训练明细','J5:K1010').formulas=train.map((_,i)=>[`=SUM(E$5:E${i+5})`,`=SUM(G$5:G${i+5})`]);
range('训练明细','C5:E1010').setNumberFormat('0.0000');range('训练明细','H5:J1010').setNumberFormat('0.00');range('训练明细','F5:G1010').setNumberFormat('#,##0');range('训练明细','K5:K1010').setNumberFormat('#,##0');
table('训练明细','A4:K1010','SftSteps');sheets['训练明细'].freezePanes.freezeRows(4);

base('训练曲线','A1:S69');title('训练曲线','SFT 训练曲线','每 25 步聚合训练日志，最后一段 6 步；验证 loss 使用实际全部验证节点。图表可在 Excel 中编辑。');
widths('训练曲线',Object.fromEntries('ABCDEFGHIJKLMNOPQRS'.split('').map(c=>[c,c==='J'?3:12])));
const binCount=Math.ceil(train.length/25);
range('训练曲线','A4:G4').values=[['区段末步数','平均训练loss','平均梯度范数','平均步耗时（秒）','平均监督token','峰值Metal（GB）','累计步耗时（秒）']];header('训练曲线','A4:G4');range('训练曲线','A4:G4').format.rowHeight=46;
range('训练曲线',`A5:G${4+binCount}`).formulas=Array.from({length:binCount},(_,i)=>{const first=5+i*25,last=Math.min(first+24,1010);return [`='训练明细'!A${last}`,`=AVERAGE('训练明细'!C${first}:C${last})`,`=AVERAGE('训练明细'!D${first}:D${last})`,`=AVERAGE('训练明细'!E${first}:E${last})`,`=AVERAGE('训练明细'!G${first}:G${last})`,`=MAX('训练明细'!H${first}:H${last})`,`='训练明细'!J${last}`];});
range('训练曲线',`B5:G${4+binCount}`).setNumberFormat('0.000');
range('训练曲线','A48:B54').values=[['验证步数','验证loss'],[0,trained.baseline_valid_loss],...trained.checkpoints.map(x=>[x.step,x.loss])];header('训练曲线','A48:B48');range('训练曲线','B49:B54').setNumberFormat('0.0000');
// Charts occupy their own right-hand area, leaving the plotted values auditable.
chart('训练曲线','line',[`A4:A${4+binCount}`,`B4:B${4+binCount}`],['I4','Q19'],'训练 loss（25 步平均）');
chart('训练曲线','line',['A48:A54','B48:B54'],['R4','Z19'],'验证 loss');
chart('训练曲线','line',[`A4:A${4+binCount}`,`C4:C${4+binCount}`],['I22','Q37'],'裁剪前梯度范数（25 步平均）');
chart('训练曲线','line',[`A4:A${4+binCount}`,`D4:D${4+binCount}`],['R22','Z37'],'每步耗时（秒，25 步平均）');
chart('训练曲线','line',[`A4:A${4+binCount}`,`E4:E${4+binCount}`],['I40','Q55'],'每步监督 token（25 步平均）','0');
chart('训练曲线','line',[`A4:A${4+binCount}`,`F4:F${4+binCount}`],['R40','Z55'],'峰值 Metal 内存（GB）');
range('训练曲线','A58').values=[['选择第 1,006 步：验证 loss 1.61814 → 1.34422。训练 loss 与验证 loss 的统计口径不同。']];
range('训练曲线','A60').values=[['第 1,000 步为额外执行的验证节点；已留档。按原列举节点或全部节点选择，均得到第 1,006 步。']];
range('训练曲线','A62').values=[['总过程约 735 秒，包含加载、校验、验证与重载；逐步耗时列只覆盖训练更新。本轮未测能耗。']];

base('评测明细','A1:O204');title('评测明细','逐条自动指标','与“逐条对照”使用相同条目 ID；格式规则仅提示复核风险，不代表已确认游戏错误。');
widths('评测明细',{A:7,B:31,C:16,D:16,E:17,F:16,G:16,H:16,I:16,J:16,K:16,L:33,M:33,N:33,O:30});
range('评测明细','A4:O4').values=[['序号','条目ID','A COMET','B COMET','E COMET','B−A COMET','B−E COMET','A chrF','B chrF','E chrF','B−A chrF','A 格式风险','B 格式风险','E 格式风险','泄漏组ID']];header('评测明细','A4:O4');
range('评测明细','A5:O204').values=rows.map((r,i)=>[i+1,r.segment_id,r.base_COMET,r.sft_COMET,r.deepseek_COMET,null,null,r.base_chrF,r.sft_chrF,r.deepseek_chrF,null,r.base_format_risk_flags.join('；'),r.sft_format_risk_flags.join('；'),r.deepseek_format_risk_flags.join('；'),r.group_id]);
range('评测明细','F5:G204').formulas=rows.map((_,i)=>[`=D${i+5}-C${i+5}`,`=D${i+5}-E${i+5}`]);range('评测明细','K5:K204').formulas=rows.map((_,i)=>[`=I${i+5}-H${i+5}`]);
range('评测明细','C5:G204').setNumberFormat('0.0000');range('评测明细','H5:K204').setNumberFormat('0.00');range('评测明细','L5:N204').format.wrapText=true;range('评测明细','A5:O204').format.rowHeight=42;
table('评测明细','A4:O204','RowMetrics');sheets['评测明细'].freezePanes.freezeRows(4);

base('实验矩阵','A1:F25');title('实验矩阵','六个系统与两种输入条件','同一套本地 checkpoint 复用两种输入条件；当前完成的是 A0 / B0 / E0 验证集预览。');
widths('实验矩阵',{A:9,B:31,C:48,D:30,E:30,F:58});
range('实验矩阵','A4:F10').values=[['系统','模型','训练路线','条件0：基本prompt','条件1：共享资料','说明'],['A','Qwen3.5-4B 4-bit','无项目训练','valid 200条已完成','尚未执行','原版基线'],['B','同一 Qwen + SFT','1,006条真实语料，一轮SFT','valid 200条已完成','尚未执行','第1,006步adapter'],['C','同一 Qwen + SFT + GRPO','从B独立开始，多样性权重0','尚未执行','尚未执行','其他奖励权重与D相同'],['D','同一 Qwen + SFT + GRPO','从B独立开始，多样性权重0.2','尚未执行','尚未执行','采用论文完整奖励权重'],['E','DeepSeek Flash API','无项目训练','valid 200条已完成','尚未执行','返回deepseek-flash，可变API别名'],['F','同一 Qwen + 直接GRPO','从原版独立开始，多样性权重0','尚未执行','尚未执行','GRPO训练ID与C、D一致']];header('实验矩阵','A4:F4');range('实验矩阵','A5:F10').format.wrapText=true;range('实验矩阵','A5:F10').format.rowHeight=55;
range('实验矩阵','A13').values=[['数据划分']];range('实验矩阵','A13').format.font.bold=true;
range('实验矩阵','A15:C20').values=[['用途','条数','说明'],['SFT训练',1006,'与GRPO子集分组不重叠'],['GRPO训练',1003,'三分支相同ID、顺序和预算'],['验证',200,'开发和checkpoint选择'],['最终test',300,'尚未生成与评分'],['挑战test',100,'尚未生成与评分，单独报告']];header('实验矩阵','A15:C15');range('实验矩阵','A16:C20').format.rowHeight=33;range('实验矩阵','C16:C20').format.wrapText=true;

base('记录与来源','A1:C33');title('记录与来源','记录与来源','真实 Elder Kings 2 英中语料；文章使用时保留批次、指标定义和实验限制。');
widths('记录与来源',{A:25,B:115,C:36});
const notes=[
 ['使用','在“逐条对照”黄色“我的评价”列写自由文本。可比较错译、漏译、措辞、术语或记录暂不能确定之处。',''],
 ['保存','填写后在 Excel 中保存工作簿；这些是你的人工评价，初始为空。',''],
 ['后续追加','新增模型结果按条目ID匹配。更新前先备份并读取本工作簿，保留“我的评价”和行顺序，不直接重建覆盖。',''],
 ['评审口径','此表显示模型名称，也已提供自动指标，不属于匿名盲评。不要将随手标注当作独立盲评实验。',''],
 ['数据快照','当前为 2026-09-22 验证集 v2，200条、21组；原文、参考与三组译文原样搬入。',''],
 ['SFT训练','2026-09-22_sft_01：1,006次更新、rank8、最后16层、学习率1e-5、batch1，选择第1,006步。',''],
 ['基座','mlx-community/Qwen3.5-4B-MLX-4bit；revision 32f3e8ecf65426fc3306969496342d504bfa13f3。',''],
 ['COMET','Unbabel/wmt22-comet-da；revision 2760a223ac957f30acfb18c8aa649b01cf1d75f2；float32，未对评测分数裁剪。','https://huggingface.co/Unbabel/wmt22-comet-da'],
 ['BLEU','SacreBLEU 2.6.0，corpus BLEU，zh分词、exp平滑；0–100量表。','https://github.com/mjpost/sacrebleu'],
 ['chrF','SacreBLEU 2.6.0，chrF2，字符n=6、词n=0、忽略空白。',''],
 ['统计区间','以泄漏组为单位做2,000次配对bootstrap，seed42；未消除checkpoint选择偏差，没有多重比较校正。',''],
 ['训练波动','只运行一个训练seed。当前区间不估计训练初始化与采样的跨run波动。',''],
 ['训练资料','ParaTranz项目5600中文导出，与安装的英文mod按localization key对齐；项目参考译文不是独立认证金标准。','https://paratranz.cn/projects/5600'],
 ['许可','按当前项目来源记录，CC BY-NC 4.0；本工作簿含项目文本，只在已授权范围内使用，公开范围尚未核实。','https://creativecommons.org/licenses/by-nc/4.0/'],
 ['DeepSeek','官方接口返回deepseek-flash，非思考、temperature0；200次请求，输入26,211、输出7,203 token，未推算金额。','https://api-docs.deepseek.com/'],
 ['GRPO来源','Diversity-Aware Literary Machine Translation with Multi-Reward Policy Optimization，EAMT 2026。','https://aclanthology.org/2026.eamt-1.17/'],
 ['GRPO权重','COMET 0.4、BLEU 0.3、多样性0.2、长度0.1；C和F只把多样性贡献置零，不重分配。训练尚未完成。',''],
 ['GRPO适配','计划中文BLEU、可见字符长度、MLX同基座、组大小4；原论文权重保持固定。',''],
 ['日志与图表','原始JSONL日志继续保留；Excel图表绑定表格数据，可编辑样式，复杂bootstrap结果保留为外部计算值。',''],
 ['模型质量','loss下降或COMET上涨不能单独证明本地化质量提升；格式规则计数是复核提示，不是已确认游戏错误。','']
];
range('记录与来源',`A4:C${4+notes.length}`).values=[['项目','记录','来源链接'],...notes];header('记录与来源','A4:C4');range('记录与来源',`A5:C${4+notes.length}`).format.wrapText=true;range('记录与来源',`A5:C${4+notes.length}`).format.rowHeight=52;

await fs.mkdir(out,{recursive:true});
const inspection=await wb.inspect({kind:'table',range:'评测汇总!A4:F7',include:'values,formulas',tableMaxRows:8,tableMaxCols:6,maxChars:3500});
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:30},summary:'formula error scan',maxChars:2000});
await fs.writeFile(path.join(out,'verification.ndjson'),inspection.ndjson+'\n'+errors.ndjson+'\n');
console.log(inspection.ndjson);console.log(errors.ndjson);
const previews=[['逐条对照','A1:G7'],['评测汇总','A1:O32'],['训练曲线','I1:Z19'],['训练明细','A1:K10'],['评测明细','A1:K10'],['实验矩阵','A1:F20'],['记录与来源','A1:C12'],['训练曲线','I21:Z55']];
for(let i=0;i<previews.length;i++){const [sheetName,range]=previews[i];const image=await wb.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(out,`preview-${i+1}.png`),new Uint8Array(await image.arrayBuffer()));}
const file=await SpreadsheetFile.exportXlsx(wb);await file.save(target);
const sources=['reports/validation-2026-09-22-v2/comparison.local.json','reports/validation-2026-09-22-v2/summary.json','runs/2026-09-22_sft_01/logs/train_steps.jsonl','runs/2026-09-22_sft_01/outputs/result.json'];
const manifest={created:new Date().toISOString(),workbook:path.basename(target),sheets:names,review_rows:200,annotation_column:'逐条对照!G5:G204',annotations_initially_empty:true,sft_steps:1006,native_charts:8,font:'Helvetica Neue installed; system CJK fallback',sources:await Promise.all(sources.map(async p=>({path:p,sha256:crypto.createHash('sha256').update(await fs.readFile(path.join(root,p))).digest('hex')})))};
await fs.writeFile(path.join(out,'workbook-manifest.json'),JSON.stringify(manifest,null,2)+'\n');
console.log(JSON.stringify({workbook:target,sheets:names,review_rows:200,charts:8}));
