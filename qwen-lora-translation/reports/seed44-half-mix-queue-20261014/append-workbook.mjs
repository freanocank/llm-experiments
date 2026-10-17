import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';
const root='/workspace/llm-translation-lab/qwen-lora-translation';
const report=root+'/reports/seed44-half-mix-20261014';
const q=root+'/reports/seed44-half-mix-queue-20261014';
const original=root+'/reports/seed44-semantic-20261014/outputs/export-04/Seed44语义优化对照.xlsx';
const stage=original.replace('.xlsx','.half-stage.xlsx');
const data=JSON.parse(await fs.readFile(report+'/archive-data.json','utf8'));
const review=JSON.parse(await fs.readFile(report+'/semantic-review.json','utf8'));
if(review.status!=='ACTUAL_FULL_READING_COMPLETE')throw Error('Actual reading required');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const prior=await fs.readFile(original);await fs.writeFile(q+'/source-before-half.xlsx',prior,{flag:'wx'});
await fs.writeFile(q+'/workbook-source.json',JSON.stringify({path:original,sha256:hash(prior)},null,2));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(original));
const names=['半幅参数平均','半幅500对照','半幅训练侧'];
const s=wb.worksheets.add(names[0]);s.showGridLines=false;s.tabColor='#7C3AED';
const style=(sh,r)=>{sh.getRange(r).format.font={name:'Arial',size:11};sh.getRange(r).format.verticalAlignment='center';};
const header=(sh,r)=>{sh.getRange(r).format={fill:'#243B53',font:{name:'Arial',size:11,bold:true,color:'#FFFFFF'},horizontalAlignment:'center',verticalAlignment:'center',wrapText:true,rowHeight:32};};
style(s,'A1:H26');s.getRange('A2').values=[['50% LoRA参数平均']];s.getRange('A2').format.font={name:'Arial',size:15,bold:true,color:'#243B53'};
s.getRange('A4:H4').values=[['数据集','系统','COMET','BLEU','chrF','较原版COMET','较原版BLEU','较原版chrF']];header(s,'A4:H4');
let row=5;
for(const [split,label] of [['dev200','开发200'],['regression300','回归300']]){
 const ss=data.summaries[split],first=row;
 for(const [key,name] of [['Seed44_parent','原Seed44'],['seed44_semantic61_dpo','完整DPO'],[data.key,'50%参数版'],['DeepSeek10','DeepSeek十轮平均']]){
  const v=m=>key==='DeepSeek10'?ss.contrasts[m].DeepSeek10.mean:ss.metrics[m][key];
  s.getRange(`A${row}:H${row}`).values=[[label,name,v('COMET'),v('BLEU'),v('chrF'),null,null,null]];
  const col=key==='Seed44_parent'?'I':key==='seed44_semantic61_dpo'?'J':key===data.key?'K':null;
  if(col)s.getRange(`C${row}`).formulas=[[`=AVERAGEIFS('半幅500对照'!${col}$2:${col}$501,'半幅500对照'!A$2:A$501,A${row})`]];
  s.getRange(`F${row}:H${row}`).formulas=[[`=C${row}-C$${first}`,`=D${row}-D$${first}`,`=E${row}-E$${first}`]];
  row++;
 }
}
s.getRange('A4:B12').format.columnWidth=24;s.getRange('C4:H12').format.columnWidth=19;s.getRange('C5:C12').setNumberFormat('0.00000');s.getRange('D5:E12').setNumberFormat('0.00');s.getRange('F5:F12').setNumberFormat('+0.00000;-0.00000;0.00000');s.getRange('G5:H12').setNumberFormat('+0.00;-0.00;0.00');
s.getRange('A15:E15').values=[['数据集','指标','半幅减原版','95%描述下界','95%描述上界']];header(s,'A15:E15');let ci=16;
for(const [split,label] of [['dev200','开发200'],['regression300','回归300']])for(const m of ['COMET','BLEU','chrF']){let c=data.summaries[split].contrasts[m].Seed44_parent;s.getRange(`A${ci}:E${ci}`).values=[[label,m,c.delta,...c.ci95]];ci++;}
s.getRange('C16:E21').setNumberFormat('0.00000');s.getRange('A23').values=[['固定0.5一个比例，零新增训练。两评测集均已暴露，不能作为独立确认。']];
s.getRange('A24').values=[['开发门槛未通过，保留原Seed44。LoRA因子各取一半，不等于有效BA权重严格平均。']];
s.getRange('A25').values=[['两个训练侧目标修复保留，但求见方向、禁止靠岸仍错，并新增堵嘴译为掐脖子。']];
const rows=data.rows;const table=wb.worksheets.add(names[1]);table.showGridLines=false;style(table,'A1:M501');
table.getRange('A1:M1').values=[['数据集','词条ID','英文原文','项目参考','原Seed44','完整DPO','50%参数版','DeepSeek01','原版COMET','完整DPO COMET','50%参数 COMET','人工偏好','人工评价']];header(table,'A1:M1');
table.getRange('A2:M501').values=rows.map(r=>[r.split==='dev200'?'开发200':'回归300',r.segment_id,r.source,r.reference,r.translations.Seed44_parent,r.translations.seed44_semantic61_dpo,r.translations[data.key],r.translations.DS_01,r.COMET.Seed44_parent,r.COMET.seed44_semantic61_dpo,r.COMET[data.key],'','']);
table.getRange('A1:A501').format.columnWidth=13;table.getRange('B1:B501').format.columnWidth=27;table.getRange('C1:H501').format.columnWidth=66;table.getRange('C2:H501').format.wrapText=true;table.getRange('C2:H501').format.verticalAlignment='top';table.getRange('I1:K501').format.columnWidth=18;table.getRange('I2:K501').setNumberFormat('0.00000');table.getRange('L1:M501').format.columnWidth=28;table.getRange('L2:M501').format.fill='#FFF1BF';
for(let i=0;i<500;i++){const r=rows[i],text=[r.source,r.reference,r.translations.Seed44_parent,r.translations.seed44_semantic61_dpo,r.translations[data.key],r.translations.DS_01].sort((a,b)=>b.length-a.length)[0];table.getRange(`A${i+2}:M${i+2}`).format.rowHeight=Math.min(360,Math.max(54,Math.ceil(text.length/75)*14+10));}
table.tables.add('A1:M501',true,'HalfParameterComparison500');table.freezePanes.freezeRows(1);table.freezePanes.freezeColumns(2);
table.getRange('O1').values=[['数据来源：'+report+'/archive-data.json；原始输出和评分来源由full500-independent-audit.json核验。']];
const d=wb.worksheets.add(names[2]);d.showGridLines=false;style(d,'A1:I13');d.getRange('A1:I1').values=[['词条ID','原文','项目原译','原Seed44','完整DPO','50%参数版','助手阅读意见','人工偏好','人工评价']];header(d,'A1:I1');const note=Object.fromEntries(review.training_side.map(r=>[r.segment_id,r.assessment]));
d.getRange('A2:I13').values=data.side.map(r=>[r.segment_id,r.source,r.reference,r.parent,r.full_DPO,r.half,note[r.segment_id],'','']);d.getRange('A1:A13').format.columnWidth=27;d.getRange('B1:G13').format.columnWidth=66;d.getRange('B2:G13').format.wrapText=true;d.getRange('B2:G13').format.verticalAlignment='top';d.getRange('H1:I13').format.columnWidth=28;d.getRange('H2:I13').format.fill='#FFF1BF';
for(let i=0;i<12;i++){const r=data.side[i],length=Math.max(...[r.source,r.reference,r.parent,r.full_DPO,r.half].map(x=>x.length));d.getRange(`A${i+2}:I${i+2}`).format.rowHeight=Math.min(360,Math.max(54,Math.ceil(length/75)*14+10));}d.freezePanes.freezeRows(1);d.freezePanes.freezeColumns(1);
wb.recalculate();
await fs.writeFile(q+'/append-summary-inspect.ndjson',(await wb.inspect({kind:'table',range:'半幅参数平均!A4:H12',include:'values,formulas',tableMaxRows:9,tableMaxCols:8,maxChars:5000})).ndjson);
await fs.writeFile(q+'/formula-error-scan.ndjson',(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:50},maxChars:3000})).ndjson);
for(const [name,range,file] of [['半幅参数平均','A1:H26','half-summary'],['半幅500对照','A1:H3','half-translations'],['半幅训练侧','A1:F3','half-training-side'],['结果','A1:H12','old-summary-after-append']]){let blob=await wb.render({sheetName:name,range,scale:1,format:'png'});await fs.writeFile(q+'/'+file+'.png',new Uint8Array(await blob.arrayBuffer()));}
const x=await SpreadsheetFile.exportXlsx(wb);await x.save(stage);if(hash(await fs.readFile(original))!==hash(prior))throw Error('User workbook changed while staging; retain both, no commit');
console.log(JSON.stringify({status:'STAGED_PRESERVATION_AND_VISUAL_PENDING',stage,sheets:8,oldChartsPreserved:4,newManualBlanks:1024}));
