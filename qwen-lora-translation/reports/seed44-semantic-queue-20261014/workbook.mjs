import fs from 'node:fs/promises';
import path from 'node:path';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const root='/workspace/llm-translation-lab/qwen-lora-translation';
const report=path.join(root,'reports/seed44-semantic-20261014');
const data=JSON.parse(await fs.readFile(path.join(report,'archive-data.json'),'utf8'));
const review=JSON.parse(await fs.readFile(path.join(report,'semantic-review.json'),'utf8'));
if(review.status!=='ACTUAL_FULL_CASE_AND_TRAINING_SIDE_READING_COMPLETE')throw Error('Actual semantic reading required');
const diagnosticNotes=Object.fromEntries(review.training_side.map(r=>[r.segment_id,r.assessment]));
const audit=JSON.parse(await fs.readFile(path.join(root,'reports/seed44-semantic-queue-20261014/full500-independent-audit.json'),'utf8'));
if(audit.status!=='PASS'||data.comparison500.length!==500) throw Error('Full scientific audit required');
const out=path.join(report,'outputs','export-04');
await fs.mkdir(out,{recursive:true});
const dest=path.join(out,process.argv.includes('--stage')?'Seed44语义优化对照.stage.xlsx':'Seed44语义优化对照.xlsx');
try { await fs.access(dest); throw Error('Never overwrite an existing review workbook'); } catch(e){if(e.code!=='ENOENT')throw e;}
const wb=Workbook.create();
const names=['结果','500条对照','训练曲线','61对偏好','训练侧对照'];
const sheets=Object.fromEntries(names.map(n=>[n,wb.worksheets.add(n)]));
const navy='#243B53', blue='#2563EB', amber='#FFF1BF', gray='#64748B';
function base(s,range){s.showGridLines=false;s.getRange(range).format.font={name:'Arial',size:11};s.getRange(range).format.verticalAlignment='center';}
function head(s,range){s.getRange(range).format={fill:navy,font:{name:'Arial',size:11,bold:true,color:'#FFFFFF'},horizontalAlignment:'center',verticalAlignment:'center',wrapText:true,rowHeight:32};}
function title(s,t){s.getRange('A2').values=[[t]];s.getRange('A2').format.font={name:'Arial',size:15,bold:true,color:navy};}
function height(t,width){return Math.min(360,Math.max(54,Math.ceil(String(t).length/width)*14+10));}
const raw=sheets['500条对照'];
base(raw,'A1:L501');
raw.getRange('A1:L1').values=[['数据集','词条ID','英文原文','项目参考','原Seed44','新版','DeepSeek第1轮','原Seed44 COMET','新版 COMET','DeepSeek01 COMET','人工偏好','人工评价']];
raw.getRange('A2:L501').values=data.comparison500.map(r=>[r.split==='dev200'?'开发200':'回归300',r.segment_id,r.source,r.reference,r.translations.Seed44_parent,r.translations[data.key],r.translations.DS_01,r.COMET.Seed44_parent,r.COMET[data.key],r.COMET.DS_01,'','']);
head(raw,'A1:L1');raw.getRange('A1:A501').format.columnWidth=13;raw.getRange('B1:B501').format.columnWidth=27;
raw.getRange('C1:G501').format.columnWidth=66;raw.getRange('C2:G501').format.wrapText=true;raw.getRange('C2:G501').format.verticalAlignment='top';
raw.getRange('H1:J501').format.columnWidth=18;raw.getRange('H2:J501').setNumberFormat('0.00000');
raw.getRange('K1:L501').format.columnWidth=28;raw.getRange('K2:L501').format.fill=amber;
for(let i=0;i<500;i++){const r=data.comparison500[i];raw.getRange(`A${i+2}:L${i+2}`).format.rowHeight=height([r.source,r.reference,r.translations.Seed44_parent,r.translations[data.key],r.translations.DS_01].sort((a,b)=>b.length-a.length)[0],75);}
raw.freezePanes.freezeRows(1);raw.freezePanes.freezeColumns(2);raw.tables.add('A1:L501',true,'TranslationComparison500');

const sum=sheets['结果'];base(sum,'A1:Q40');sum.tabColor=navy;title(sum,'Seed44语义优化对照');
sum.getRange('A4:H4').values=[['数据集','系统','COMET','BLEU','chrF','COMET较原版','BLEU较原版','chrF较原版']];head(sum,'A4:H4');
let row=5;
for(const [split,label] of [['dev200','开发200'],['regression300','回归300']]){
 const ss=data.summaries[split],start=row;
 for(const [system,name] of [['Seed44_parent','原Seed44'],[data.key,'新版DPO'],['deployment61_dpo','旧起点同61 DPO'],['DeepSeek10','DeepSeek十轮平均']]){
  const metric=m=>system==='DeepSeek10'?ss.contrasts[m].DeepSeek10.mean:ss.metrics[m][system];
  sum.getRange(`A${row}:H${row}`).values=[[label,name,metric('COMET'),metric('BLEU'),metric('chrF'),null,null,null]];
  if(system==='Seed44_parent')sum.getRange(`C${row}`).formulas=[[`=AVERAGEIFS('500条对照'!H$2:H$501,'500条对照'!A$2:A$501,A${row})`]];
  if(system===data.key)sum.getRange(`C${row}`).formulas=[[`=AVERAGEIFS('500条对照'!I$2:I$501,'500条对照'!A$2:A$501,A${row})`]];
  sum.getRange(`F${row}:H${row}`).formulas=[[`=C${row}-C$${start}`,`=D${row}-D$${start}`,`=E${row}-E$${start}`]];
  row++;
 }
}
sum.getRange('A4:B12').format.columnWidth=24;sum.getRange('C4:H12').format.columnWidth=19;sum.getRange('C5:C12').setNumberFormat('0.00000');sum.getRange('D5:E12').setNumberFormat('0.00');sum.getRange('F5:F12').setNumberFormat('+0.00000;-0.00000;0.00000');sum.getRange('G5:H12').setNumberFormat('+0.00;-0.00;0.00');sum.getRange('A5:H12').format.rowHeight=28;
sum.getRange('A15').values=[['开发200和回归300均已反复使用，本轮不构成独立确认。']];
sum.getRange('A16').values=[['BLEU与chrF为整套语料计算；DeepSeek采用十轮完整结果平均。']];
sum.getRange('A18:D18').values=[['固定偏好对','正式更新','样本曝光','学习率']];head(sum,'A18:D18');sum.getRange('A19:D19').values=[[61,44,88,1e-6]];sum.getRange('D19').setNumberFormat('0.0E+00');
sum.getRange('A21').values=[['仅改变训练起点及必需的参考策略；数据、顺序及优化预算保持。']];
sum.getRange('A23:H23').values=[['数据集','指标','新版减原版','95%描述下界','95%描述上界',null,null,null]];head(sum,'A23:E23');
let cr=24;for(const [split,label] of [['dev200','开发200'],['regression300','回归300']])for(const m of ['COMET','BLEU','chrF']){const v=data.summaries[split].contrasts[m].Seed44_parent;sum.getRange(`A${cr}:E${cr}`).values=[[label,m,v.delta,...v.ci95]];cr++;}
sum.getRange('C24:E29').setNumberFormat('0.00000');sum.getRange('A31').values=[['人工评价栏位于各逐条对照表末尾，淡黄色单元格可填写。']];

const tr=sheets['训练曲线'];base(tr,'A1:U48');title(tr,'训练过程');tr.getRange('A4:G4').values=[['更新步','DPO loss','梯度范数（裁剪前）','偏好margin','更新耗时（秒）','累计峰值（GiB）','累计样本曝光']];head(tr,'A4:G4');
tr.getRange('A5:G48').values=data.training_steps.map(r=>[r.step,r.loss,r.gradient_norm_before_clip,r.preference_margin,r.seconds,r.peak_metal_gb*1e9/(1024**3),r.examples_seen]);tr.getRange('A4:G48').format.columnWidth=23;tr.getRange('B5:F48').setNumberFormat('0.0000');tr.freezePanes.freezeRows(4);
for(const [col,titleText,top,bottom] of [['B','DPO训练损失',4,18],['C','裁剪前梯度范数',20,34],['D','训练偏好margin',36,50]]){
 const chart=tr.charts.add('line',[tr.getRange('A4:A48'),tr.getRange(`${col}4:${col}48`)]);chart.title=titleText;chart.titleTextStyle.fontSize=13;chart.titleTextStyle.typeface='Arial';chart.hasLegend=false;chart.xAxis={axisType:'textAxis',textStyle:{typeface:'Arial',fontSize:11}};chart.yAxis={numberFormatCode:'0.000',numberFormatSourceLinked:false,textStyle:{typeface:'Arial',fontSize:11}};chart.series.items[0].line={fill:blue,width:2,style:'solid'};chart.setPosition(`I${top}`,`Q${bottom}`);
}
tr.getRange('I52').values=[['曲线反映训练拟合；翻译质量需结合结果表与逐条语义检查。']];
tr.getRange('A51:B54').values=[['更新步','完整200验证CE'],[0,data.training_result.initial_valid_loss],...data.training_result.checkpoints.map(r=>[r.step,r.valid_loss])];
head(tr,'A51:B51');tr.getRange('B52:B54').setNumberFormat('0.000000');
const validChart=tr.charts.add('line',tr.getRange('A51:B54'));validChart.title='完整200条验证CE';validChart.titleTextStyle.typeface='Arial';validChart.hasLegend=false;validChart.yAxis={numberFormatCode:'0.0000',numberFormatSourceLinked:false,textStyle:{typeface:'Arial'}};validChart.series.items[0].line={fill:blue,width:2,style:'solid'};validChart.setPosition('I55','Q69');

const pairs=sheets['61对偏好'];base(pairs,'A1:G62');pairs.getRange('A1:G1').values=[['词条ID','英文原文','项目原译','历史真实负例','原复核理由','人工结论','人工备注']];head(pairs,'A1:G1');pairs.getRange('A2:G62').values=data.training_pairs.map(p=>[p.segment_id,p.source,p.project_target,p.rejected_candidate,(p.review_reason??p.review?.reason_zh),'','']);pairs.getRange('A1:A62').format.columnWidth=27;pairs.getRange('B1:E62').format.columnWidth=66;pairs.getRange('B2:E62').format.wrapText=true;pairs.getRange('B2:E62').format.verticalAlignment='top';pairs.getRange('F1:G62').format.columnWidth=28;pairs.getRange('F2:G62').format.fill=amber;pairs.freezePanes.freezeRows(1);pairs.freezePanes.freezeColumns(1);
for(let i=0;i<61;i++){let p=data.training_pairs[i];pairs.getRange(`A${i+2}:G${i+2}`).format.rowHeight=height([p.source,p.project_target,p.rejected_candidate].sort((a,b)=>b.length-a.length)[0],75);}
const dg=sheets['训练侧对照'];base(dg,'A1:J13');dg.getRange('A1:J1').values=[['词条ID','英文原文','项目原译','原Seed44','新版','原版停止原因','新版停止原因','助手阅读意见','人工结论','人工备注']];head(dg,'A1:J1');dg.getRange('A2:J13').values=data.training_side12.map(r=>[r.segment_id,r.source,r.reference,r.parent,r.new,r.parent_stop,r.new_stop,diagnosticNotes[r.segment_id],'','']);dg.getRange('A1:A13').format.columnWidth=27;dg.getRange('B1:E13').format.columnWidth=66;dg.getRange('B2:E13').format.wrapText=true;dg.getRange('B2:E13').format.verticalAlignment='top';dg.getRange('F1:G13').format.columnWidth=16;dg.getRange('H1:J13').format.columnWidth=40;dg.getRange('I2:J13').format.fill=amber;dg.freezePanes.freezeRows(1);dg.freezePanes.freezeColumns(1);
for(let i=0;i<12;i++){let r=data.training_side12[i];dg.getRange(`A${i+2}:J${i+2}`).format.rowHeight=height([r.source,r.reference,r.parent,r.new].sort((a,b)=>b.length-a.length)[0],75);}
wb.recalculate();
const inspected=await wb.inspect({kind:'table',range:'结果!A4:H12',include:'values,formulas',tableMaxRows:9,tableMaxCols:8,maxChars:5000});
await fs.writeFile(path.join(out,'summary-inspection.json'),inspected.ndjson);
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:50},maxChars:3000});await fs.writeFile(path.join(out,'formula-error-scan.json'),errors.ndjson);
for(const [sheet,range,file] of [['结果','A1:H32','summary'],['500条对照','A1:G3','translations'],['训练曲线','I2:Q69','training-charts'],['61对偏好','A1:E3','preferences'],['训练侧对照','A1:E3','training-side']]){
 const image=await wb.render({sheetName:sheet,range,scale:1,format:'png'});await fs.writeFile(path.join(out,file+'.png'),new Uint8Array(await image.arrayBuffer()));
}
const xlsx=await SpreadsheetFile.exportXlsx(wb);await xlsx.save(dest);
console.log(JSON.stringify({status:'EXPORTED_VISUAL_AND_XML_REVIEW_PENDING',path:dest,sheets:names.length,charts:4,review_blanks:1146}));
