import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {SpreadsheetFile, FileBlob} from '@oai/artifact-tool';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const folder=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const target=path.join(folder,'实验记录与译文评价.xlsx');
const report=path.join(root,'reports/grpo-2026-09-22');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const summary=await read(path.join(report,'summary.json'));
const comparison=await read(path.join(report,'comparison.local.json'));
const logs=await read(path.join(report,'training_steps.json'));
const oldBytes=await fs.readFile(target),oldHash=digest(oldBytes);
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(target));
const oldNames=wb.worksheets.items.map(s=>s.name);
if(oldNames.includes('GRPO矩阵'))throw new Error('GRPO already appended; use a deliberate new analysis version');
if(summary.records!==200||['C','D','F'].some(a=>logs[a].length!==1003))throw new Error('Incomplete formal results');
const review=wb.worksheets.getItem('逐条对照');
const oldValues=review.getRange('A4:P204').values,oldFormulas=review.getRange('A4:P204').formulas;
if(oldValues[0][9]!=='我的评价'||oldValues[0][10]!=='条目ID')throw new Error('Review structure changed');
if(review.getRange('Q4:S204').values.flat().some(x=>x!==null&&x!==''))throw new Error('New columns occupied');
const byId=new Map(comparison.map(r=>[r.segment_id,r]));
if(byId.size!==200||oldValues.slice(1).some(r=>!byId.has(r[10])))throw new Error('Review IDs differ');
const oldNotes=oldValues.slice(1).map(r=>[r[10],r[9]??null]);
const frozenSheets=oldNames.filter(n=>n!=='逐条对照');
const snapshot=n=>{const s=wb.worksheets.getItem(n);return JSON.stringify({values:s.getUsedRange(true).values,formulas:s.getUsedRange(true).formulas,charts:s.charts.items.map(c=>[c.type,c.title.text,c.series.items.map(x=>[x.formula,c.type==='scatter'?'':x.categoryFormula])])});};
const beforeSheets=new Map(frozenSheets.map(n=>[n,snapshot(n)]));
const tablePaths=execFileSync('/usr/bin/unzip',['-Z1',target],{encoding:'utf8'}).split('\n').filter(p=>/^xl\/tables\/.*\.xml$/.test(p));
for(const p of tablePaths){const xml=execFileSync('/usr/bin/unzip',['-p',target,p],{encoding:'utf8'});if(xml.includes('name="TranslationReview"')&&xml.includes('<filterColumn'))throw new Error('Active review filters require preservation before resizing');}
const font='Helvetica Neue';
const header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:44};
review.getRange('Q4:S4').values=[['C：SFT＋GRPO','D：SFT＋GRPO＋多样性','F：直接GRPO']];
review.getRange('Q4:S4').format=header;
review.getRange('Q5:S204').values=oldValues.slice(1).map(r=>{const v=byId.get(r[10]);return [v.C,v.D,v.F];});
review.getRange('Q5:S204').format={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
review.getRange('Q:S').format.columnWidth=38;
const table=review.tables.items.find(t=>t.name==='TranslationReview');
if(!table)throw new Error('Review table missing');
const tableStyle=table.style;table.delete();
review.tables.add('A4:S204',true,'TranslationReview').style=tableStyle;
review.getRange('A2').values=[['200条验证文本；J列“我的评价”保持原位。Q／R／S列追加三个GRPO系统的所选checkpoint译文。']];
for(let i=0;i<200;i++){
  const range=review.getRange(`Q${i+5}:S${i+5}`);
  const lines=range.values[0].map(t=>String(t??'').split('\n').reduce((n,s)=>n+Math.max(1,Math.ceil([...s].reduce((v,c)=>v+(c.codePointAt(0)>255?14:7),0)/(38*7))),0));
  range.format.rowHeight=Math.max(range.format.rowHeight??0,Math.min(405,Math.max(...lines)*16+24));
}
function sheet(name,range){const s=wb.worksheets.add(name);s.showGridLines=false;s.getRange(range).format={font:{name:font,size:11,color:'#293647'},rowHeight:25};s.getRange('A:N').format.columnWidth=16;return s;}
const matrix=sheet('GRPO矩阵','A1:N100');
matrix.getRange('A1').values=[['GRPO 验证集对照']];matrix.getRange('A1').format.font={name:font,size:17,bold:true};
matrix.getRange('A2').values=[['同一200条验证文本，21个分组。C／D／F各1003个训练源文组，每组4个候选，按验证COMET选择checkpoint。']];
matrix.getRange('A4:L4').values=[['系统','先前SFT条次','GRPO源文组数','GRPO实际更新','所选GRPO组序号','COMET','BLEU','chrF','格式风险条数','封顶译文条数','空译文条数','所选checkpoint']];matrix.getRange('A4:L4').format=header;
const names={A:'A 原版',B:'B SFT',C:'C SFT＋GRPO',D:'D SFT＋GRPO＋多样性',E:'E DeepSeek Flash',F:'F 直接GRPO'};
const arms=['A','B','C','D','E','F'];
const oldKeys={A:'base',B:'sft',E:'deepseek'};
matrix.getRange('A5:L10').values=arms.map(a=>{const r=summary.results[a],d=summary.diagnostics[a];return [names[a],['B','C','D'].includes(a)?1006:0,r?1003:0,r?.optimizer_updates??null,r?.selected_step??null,summary.aggregate_metrics.COMET[a],summary.aggregate_metrics.BLEU[a],summary.aggregate_metrics.chrF[a],d?.format_risk_records??comparison.filter(x=>x[oldKeys[a]+'_format_risk_flags']?.length).length,d?.validation_caps??null,d?.validation_empty??comparison.filter(x=>!x[oldKeys[a]]).length,r?.selected_adapter??(a==='B'?'原SFT第1006步':'无项目adapter')];});
matrix.getRange('A5:L10').format={wrapText:true,verticalAlignment:'top',rowHeight:62};matrix.getRange('A:A').format.columnWidth=29;matrix.getRange('L:L').format.columnWidth=33;
matrix.getRange('F5:F10').setNumberFormat('0.0000');matrix.getRange('G5:H10').setNumberFormat('0.00');
matrix.getRange('A12').values=[['GRPO使用COMET与句级BLEU作为奖励；此处单独报告原始COMET、语料级BLEU和chrF，不能代替独立人工质量判断。']];
matrix.getRange('A13').values=[['验证集用于选择checkpoint，结果属于开发对照。300条test与100条challenge没有参与本表。空白更新／封顶项未在本表引入。']];
matrix.getRange('A15:J15').values=[['对照（右−左）','COMET差','95%下界','95%上界','BLEU差','95%下界','95%上界','chrF差','95%下界','95%上界']];matrix.getRange('A15:J15').format=header;
const contrasts=Object.entries(summary.contrasts);
for(const [i,[key,c]]of contrasts.entries()){
  const row=16+i,[right,left]=key.split('_minus_'),r=5+arms.indexOf(right),l=5+arms.indexOf(left);
  matrix.getRange(`A${row}:J${row}`).values=[[`${right} − ${left}`,null,...c.COMET.paired_group_bootstrap_95_percent,null,...c.BLEU.paired_group_bootstrap_95_percent,null,...c.chrF.paired_group_bootstrap_95_percent]];
  for(const [dest,source]of [['B','F'],['E','G'],['H','H']])matrix.getRange(`${dest}${row}`).formulas=[[`=${source}${r}-${source}${l}`]];
}
matrix.getRange('B16:D24').setNumberFormat('0.0000');matrix.getRange('E16:J24').setNumberFormat('0.00');
matrix.getRange('A26').values=[['同一分组配对重采样2000次，seed42；单训练种子，次级区间未作多重比较校正。分数变化不是人工胜率。']];
matrix.getRange('A28').values=[['论文方法：https://aclanthology.org/2026.eamt-1.17/；结果来源：grpo-2026-09-22/summary.json与逐条记录。']];
matrix.getRange('A29').values=[['C／D都从原第1轮SFT开始，F从原版开始；统一原精度评测。参数试验和后续SFT轮数没有混入本矩阵。']];

const detail=sheet('GRPO训练明细','A1:X3014');detail.getRange('A:X').format.columnWidth=16;
detail.getRange('A1').values=[['GRPO 逐组训练记录']];detail.getRange('A2').values=[['3009组记录，来自三组完整正式训练。每组最多一次更新，奖励零方差时跳过AdamW更新。']];
const fields=['step','segment_id','optimizer_updates','zero_variance_groups','mean_reward','reward_std','loss','gradient_norm_before_clip','learning_rate','sampling_seconds','reward_seconds','seconds','completion_tokens','caps','empty','max_logp_difference','max_candidate_mean_logp_difference','peak_metal_gb','active_metal_gb','mean_comet_raw','mean_bleu','mean_diversity','mean_length'];
detail.getRange('A4:X4').values=[['系统','源文组序号','条目ID','累计更新','累计零方差组','平均训练奖励','奖励组内标准差','策略loss','裁剪前梯度范数','学习率','采样秒数','奖励秒数','该组总秒数','候选token总数','封顶候选数','空候选数','log概率最大差','候选平均差上限','累计Metal峰值GB','Metal活动内存GB','原始COMET均值','句级BLEU均值0–1','多样性均值','长度分项均值']];
detail.getRange('A4:X4').format=header;
detail.getRange('A5:X3013').values=['C','D','F'].flatMap(a=>logs[a].map(r=>[a,...fields.map(k=>r[k])]));
detail.getRange('C:C').format.columnWidth=32;detail.getRange('F5:I3013').setNumberFormat('0.00000');detail.getRange('J5:J3013').setNumberFormat('0.00E+00');detail.getRange('K5:M3013').setNumberFormat('0.000');detail.getRange('Q5:R3013').setNumberFormat('0.000000');detail.getRange('S5:X3013').setNumberFormat('0.0000');
detail.tables.add('A4:X3013',true,'GRPOTrainingSteps');detail.freezePanes.freezeRows(4);

detail.getRange('A3').values=[['零方差组的loss／梯度／概率差按原日志记0，表示该项未计算；完整原始记录另有候选译文、奖励分项与采样概率。']];
const curves=sheet('GRPO训练曲线','A1:S166');
curves.getRange('P:S').format.font={name:font,size:11,color:'#293647'};
curves.getRange('A1').values=[['GRPO 训练曲线']];curves.getRange('A1').format.font={name:font,size:17,bold:true};
curves.getRange('A2').values=[['每50组汇总，末窗口3组；采样点等距显示。C／D奖励定义不同，总奖励不能直接用来排名。']];
curves.getRange('A3').values=[['策略loss接近0受组内优势归一化影响，不表示译文完美；质量比较使用“GRPO矩阵”中的验证指标。']];
function chart(s,type,source,title,position,format,legend=true){
  const c=s.charts.add(type,source);c.setPosition(...position);c.title=title;c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.hasLegend=legend;
  c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};
  c.yAxis={numberFormatCode:format,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};
  if(legend)c.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};
  return c;
}
const metrics=[
  ['mean_reward','F','训练奖励（组间定义不同）','0.00','AVERAGE'],
  ['loss','H','策略loss（50组均值）','0.00000','AVERAGE'],
  ['gradient_norm_before_clip','I','裁剪前梯度范数（50组均值）','0.0','AVERAGE'],
  ['learning_rate','J','学习率（50组均值）','0.0E+00','AVERAGE'],
  ['seconds','M','训练耗时（秒／组，50组均值）','0.00','AVERAGE'],
  ['completion_tokens','N','四候选token总数（50组均值）','0','AVERAGE'],
  ['peak_metal_gb','S','累计Metal峰值（GB）','0.00','MAX'],
  ['mean_comet_raw','U','采样译文COMET（50组均值）','0.00','AVERAGE'],
  ['mean_bleu','V','采样句级BLEU（0–1，50组均值）','0.00','AVERAGE'],
  ['mean_diversity','W','采样多样性（50组均值）','0.00','AVERAGE'],
  ['mean_length','X','长度奖励分项（50组均值）','0.00','AVERAGE'],
  ['max_logp_difference','Q','log概率差（每50组最大值）','0.0000','MAX'],
];
for(const [m,[key,col,title,format,fn]]of metrics.entries()){
  const top=5+m*25;
  curves.getRange(`P${top}:S${top}`).values=[['源文组序号','C','D','F']];curves.getRange(`P${top}:S${top}`).format=header;
  for(let window=0;window<21;window++){
    const row=top+window+1,begin=window*50,end=Math.min(begin+50,1003);
    curves.getRange(`P${row}`).values=[[String(end)]];
    curves.getRange(`Q${row}:S${row}`).formulas=[['C','D','F'].map((a,index)=>`=${fn}('GRPO训练明细'!${col}${5+index*1003+begin}:${col}${4+index*1003+end})`)];
  }
  curves.getRange(`Q${top+1}:S${top+21}`).setNumberFormat(format);
  const y=5+Math.floor(m/2)*26,left=m%2===0?'A':'H',right=m%2===0?'G':'N';
  chart(curves,'line',curves.getRange(`P${top}:S${top+21}`),title+'（等距采样点）',[`${left}${y}`,`${right}${y+21}`],format);
}
matrix.getRange('P11:R11').values=[['系统','COMET','BLEU']];
for(const [i,a]of arms.entries()){
  matrix.getRange(`P${12+i}`).values=[[a]];
  matrix.getRange(`Q${12+i}:R${12+i}`).formulas=[[`=F${5+i}`,`=G${5+i}`]];
}
chart(matrix,'line',matrix.getRange('P11:Q17'),'验证COMET（纵轴局部放大）',['A32','G49'],'0.000',false);
chart(matrix,'line',[matrix.getRange('P11:P17'),matrix.getRange('R11:R17')],'语料级BLEU（纵轴局部放大）',['H32','N49'],'0.0',false);
matrix.getRange('P4:S4').values=[['源文组序号','C','D','F']];matrix.getRange('P4:S4').format=header;
matrix.getRange('P5:S8').values=[250,500,750,1003].map((step,i)=>[String(step),...['C','D','F'].map(a=>summary.checkpoints[a][i].valid_COMET)]);
matrix.getRange('Q5:S8').setNumberFormat('0.0000');
chart(matrix,'line',matrix.getRange('P4:S8'),'四个验证节点COMET（采样点等距）',['A52','N71'],'0.000');
matrix.getRange('A73').values=[['训练采样使用完整FP32算术；本表验证译文在独立进程恢复历史推理精度生成。四个节点全部保留，同分选择较早节点。']];

if(JSON.stringify(oldValues)!==JSON.stringify(review.getRange('A4:P204').values)||JSON.stringify(oldFormulas)!==JSON.stringify(review.getRange('A4:P204').formulas))throw new Error('Existing translations, notes or formulas changed');
if(JSON.stringify(oldNotes)!==JSON.stringify(review.getRange('A5:P204').values.map(r=>[r[10],r[9]??null])))throw new Error('Human review notes changed');
for(const n of frozenSheets)if(beforeSheets.get(n)!==snapshot(n))throw new Error('Unrelated sheet changed: '+n);
for(let a=0;a<3;a++)for(let m=0;m<metrics.length;m++)for(let w=0;w<21;w++){
  const [key,,,,fn]=metrics[m],vals=logs[['C','D','F'][a]].slice(w*50,Math.min(w*50+50,1003)).map(r=>r[key]);
  const expected=fn==='MAX'?Math.max(...vals):vals.reduce((x,y)=>x+y,0)/vals.length;
  const actual=curves.getRangeByIndexes(5+m*25+w,16+a,1,1).values[0][0];
  if(typeof actual!=='number'||Math.abs(expected-actual)>Math.max(1e-10,Math.abs(expected)*1e-10))throw new Error('Curve formula differs: '+[a,m,w,expected,actual]);
}
const errorScan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:30},summary:'GRPO workbook formula scan'});
await fs.writeFile(path.join(folder,'grpo-formula-scan.ndjson'),errorScan.ndjson);
for(const [sheetName,range,name]of [['GRPO矩阵','A1:L29','grpo-matrix.png'],['GRPO矩阵','A32:N71','grpo-validation-charts.png'],['GRPO训练曲线','A1:N26','grpo-training-charts-1.png'],['GRPO训练曲线','A31:N52','grpo-training-charts-2.png'],['GRPO训练曲线','A57:N78','grpo-training-charts-3.png'],['GRPO训练曲线','A83:N104','grpo-training-charts-4.png'],['GRPO训练曲线','A109:N130','grpo-training-charts-5.png'],['GRPO训练曲线','A135:N156','grpo-training-charts-6.png'],['GRPO训练明细','A1:J8','grpo-training-detail.png'],['逐条对照','Q4:S7','grpo-review-columns.png']]){
  const preview=await wb.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(folder,name),new Uint8Array(await preview.arrayBuffer()));
}
await fs.mkdir(path.join(folder,'.backups'),{recursive:true});
const stamp=new Date().toISOString().replaceAll(':','-').replaceAll('.','-');
const temp=path.join(folder,'.grpo-updating.xlsx');await(await SpreadsheetFile.exportXlsx(wb)).save(temp);
if(digest(await fs.readFile(target))!==oldHash)throw new Error('Workbook changed during update; latest annotations preserved on disk');
const backup=path.join(folder,'.backups',`${stamp}.xlsx.bak`);await fs.writeFile(backup,oldBytes,{flag:'wx'});await fs.rename(temp,target);
const receipt={updated_utc:new Date().toISOString(),prior_sha256:oldHash,current_sha256:digest(await fs.readFile(target)),backup,
  source_summary_sha256:digest(await fs.readFile(path.join(report,'summary.json'))),
  original_review_cells_and_notes_unchanged:true,unrelated_sheets_unchanged:true,added_translations:600,added_training_rows:3009,
  worksheets:wb.worksheets.items.map(s=>s.name),chart_count:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),
  native_chart_bindings:wb.worksheets.items.filter(s=>s.name.startsWith('GRPO')).map(s=>({sheet:s.name,charts:s.charts.items.map(c=>({type:c.type,title:c.title.text,series:c.series.items.map(x=>({formula:x.formula,categories:x.categoryFormula}))}))}))};
await fs.writeFile(path.join(folder,'grpo-update-receipt.json'),JSON.stringify(receipt,null,2)+'\n');
await fs.copyFile(fileURLToPath(import.meta.url),path.join(folder,'grpo-workbook-builder.mjs'));
console.log(JSON.stringify({added_translations:600,added_training_rows:3009,sheets:receipt.worksheets.length,charts:receipt.chart_count}));
