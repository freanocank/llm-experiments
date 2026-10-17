import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {SpreadsheetFile,FileBlob} from '@oai/artifact-tool';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const folder=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const target=path.join(folder,'实验记录与译文评价.xlsx');
const stage=path.join(folder,'.cfinal-expanded-staging.xlsx');
const receiptPath=path.join(folder,'cfinal-expanded-update-receipt.json');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=async(p,o)=>fs.writeFile(p,JSON.stringify(o,null,2)+'\n');
if(process.argv.includes('--commit')){
  const r=await read(receiptPath),check=await read(path.join(folder,'cfinal-expanded-preservation-check.json'));
  if(r.status!=='STAGED'||digest(await fs.readFile(target))!==r.prior_sha256||digest(await fs.readFile(stage))!==r.staged_sha256||check.errors.length||check.new_sha256!==r.staged_sha256)throw new Error('Stale workbook or failed saved-file verification; no overwrite');
  r.backup=path.join(folder,'.backups',`cfinal-expanded-${new Date().toISOString().replaceAll(':','-')}.xlsx.bak`);
  await fs.copyFile(target,r.backup,1);await fs.rename(stage,target);
  r.status='COMMITTED';r.committed_utc=new Date().toISOString();r.current_sha256=digest(await fs.readFile(target));await write(receiptPath,r);console.log(JSON.stringify(r));process.exit(0);
}
const input=target;
const priorHash=digest(await fs.readFile(input));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
async function render(sheetName,range,name){const b=await wb.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(folder,name),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--chart-help')){console.log(wb.help('chart axis minimum',{search:'minimum|minimumScale|min|scaling',include:'index,notes,examples',maxChars:6000}).ndjson);process.exit(0);}
if(process.argv.includes('--inspect')){
  const prefix='cfinal-expanded';
  for(const [sheet,range,name]of [['逐条对照','R4:S7',`${prefix}-before-review.png`],['GRPO检查点','A1:J24',`${prefix}-before-matrix.png`],['GRPO检查点','A25:N42',`${prefix}-before-validation.png`]])await render(sheet,range,name);
  console.log(JSON.stringify({input_sha256:priorHash,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)}));process.exit(0);
}
const matchedArg=process.argv.indexOf('--matched-report');
if(matchedArg<0||!process.argv[matchedArg+1])throw new Error('A completed matched-control report is required');
const sourceDirs={C:path.join(root,'reports/metricx-grpo-c-20260923'),endpoint:path.join(root,'reports/metricx-checkpoint-preview-20260923-c1003'),fresh:path.join(root,'reports/sft-expanded-expanded_fresh-20260923'),matched:path.resolve(root,process.argv[matchedArg+1])};
const sourceReceipts=[];
for(const [name,dir]of Object.entries(sourceDirs)){
  const file=path.join(dir,name==='endpoint'?'manifest.json':'analysis-manifest.json'),manifest=await read(file);
  for(const item of manifest.files)if(digest(await fs.readFile(path.join(dir,item.path)))!==item.sha256)throw new Error('Source artifact changed: '+item.path);
  sourceReceipts.push({name,report:path.relative(root,dir),manifest_sha256:digest(await fs.readFile(file))});
}
const cs=await read(path.join(sourceDirs.C,'summary.json')),ce=await read(path.join(sourceDirs.endpoint,'summary.json')),fsum=await read(path.join(sourceDirs.fresh,'summary.json')),match=await read(path.join(sourceDirs.matched,'summary.json'));
const selectedRows=await read(path.join(sourceDirs.C,'comparison.local.json')),endRows=await read(path.join(sourceDirs.endpoint,'comparison.local.json')),freshRows=await read(path.join(sourceDirs.fresh,'comparison.local.json')),matchedRows=await read(path.join(sourceDirs.matched,'comparison.local.json'));
const cr=cs.results.C,fr=fsum.results.expanded_fresh;
if(cs.records!==200||ce.records!==200||fsum.records!==200||match.records!==200||match.status!=='COMPLETE'||cr.selected_step!==500||cr.groups!==1003||fr.steps!==6463||fr.status!=='PASS')throw new Error('Incomplete or incompatible reports');
const grpo=(await fs.readFile(path.join(root,cs.sources.C.run,'logs/train_steps.jsonl'),'utf8')).trim().split('\n').map(JSON.parse);
const sft=(await read(path.join(sourceDirs.fresh,'training_steps.json'))).expanded_fresh;
if(grpo.length!==1003||sft.length!==6463||grpo.some((r,i)=>r.step!==i+1)||sft.some((r,i)=>r.step!==i+1))throw new Error('Training log accounting differs');
const control=await read(path.join(root,match.control.run,'outputs/result.json'));
const original=await read(path.join(root,'runs/2026-09-22_sft_01/outputs/result.json'));
const byId=rows=>{if(rows.length!==200)throw new Error('Incomplete comparison');const m=new Map(rows.map(r=>[r.segment_id,r]));if(m.size!==200)throw new Error('Duplicate IDs');return m;};
const byC=byId(selectedRows),byEnd=byId(endRows),byFresh=byId(freshRows),byMatched=byId(matchedRows);
const review=wb.worksheets.getItem('逐条对照'),gmatrix=wb.worksheets.getItem('GRPO检查点'),gdetail=wb.worksheets.getItem('GRPO训练明细');
const reviewBefore=review.getRange('A4:T204').values,reviewFormulas=review.getRange('A4:T204').formulas;
if(reviewBefore[0][9]!=='我的评价'||reviewBefore[0][10]!=='条目ID'||review.getRange('U4:V204').values.flat().some(v=>v!==null&&v!==''))throw new Error('Review append layout differs');
for(const row of reviewBefore.slice(1)){
  const id=row[10],a=byC.get(id),b=byEnd.get(id),c=byFresh.get(id),d=byMatched.get(id);
  if(!a||!b||!c||!d||a.C!==row[18]||c.expanded_fresh!==d.expanded_fresh||a.source!==b.source||a.source!==c.source||a.reference!==b.reference||a.reference!==c.reference)throw new Error('Validation ID/text mismatch '+id);
}
for(const metric of ['COMET','BLEU','chrF'])if(Math.abs(fsum.aggregate_metrics[metric].expanded_fresh-match.aggregate_metrics[metric].expanded_fresh)>1e-10)throw new Error('Fresh/matched metric mismatch');
if(wb.worksheets.items.some(s=>s.name.startsWith('扩大SFT')))throw new Error('Expanded SFT sheets already exist');
const oldDetail=JSON.stringify(gdetail.getRange('A4:Y754').values);
const frozenNames=wb.worksheets.items.filter(s=>!['逐条对照','GRPO检查点','GRPO训练明细'].includes(s.name)).map(s=>s.name);
const fingerprint=name=>{const s=wb.worksheets.getItem(name);return JSON.stringify({values:s.getUsedRange(true).values,formulas:s.getUsedRange(true).formulas,charts:s.charts.items.map(c=>[c.type,c.title.text,c.series.items.map(x=>[x.formula,x.categoryFormula])])});};
const snapshots=new Map(frozenNames.map(n=>[n,fingerprint(n)]));
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:44};
function resizeTable(sheet,name,range){const t=sheet.tables.items.find(t=>t.name===name);if(!t)throw new Error('Missing table');const options={style:t.style,showHeaders:t.showHeaders,showTotals:t.showTotals,showBandedColumns:t.showBandedColumns,showFilterButton:t.showFilterButton};t.delete();const n=sheet.tables.add(range,true,name);for(const [key,v]of Object.entries(options))if(v!==undefined)n[key]=v;}
for(const p of execFileSync('/usr/bin/unzip',['-Z1',target],{encoding:'utf8'}).split('\n').filter(p=>/^xl\/tables\/.*\.xml$/.test(p))){const xml=execFileSync('/usr/bin/unzip',['-p',target,p],{encoding:'utf8'});if((xml.includes('name="TranslationReview"')||xml.includes('name="MetricXGRPOPreviewTraining"'))&&/<(?:\w+:)?filterColumn/.test(xml))throw new Error('Active table filter needs preservation');}
review.getRange('S4').values=[['C：GRPO最终所选（500组）']];
review.getRange('U4:V4').values=[['C：GRPO训练终点（1003组／未选）',`扩大SFT fresh（所选${fr.selected_step}步）`]];review.getRange('U4:V4').format=header;
review.getRange('U5:V204').values=reviewBefore.slice(1).map(r=>[byEnd.get(r[10]).candidate,byFresh.get(r[10]).expanded_fresh]);review.getRange('U5:V204').format=body;review.getRange('U:V').format.columnWidth=38;
resizeTable(review,'TranslationReview','A4:V204');
review.getRange('A2').values=[['同一200条开发验证文本；J列可填写评价。S列是C最终所选500组，U列保留1003组终点，V列是扩大SFT fresh所选译文。']];
for(let row=5;row<=204;row++){const r=review.getRange(`U${row}:V${row}`);const lines=r.values[0].map(t=>String(t??'').split('\n').reduce((n,l)=>n+Math.max(1,Math.ceil([...l].reduce((sum,c)=>sum+(c.codePointAt(0)>255?14:7),0)/266)),0));r.format.rowHeight=Math.max(r.format.rowHeight??0,Math.min(405,Math.max(...lines)*16+24));}
gmatrix.getRange('A1').values=[['GRPO C 完整训练与选点']];
gmatrix.getRange('A2').values=[['训练完成1003组，965次更新；按验证MetricX最低值选中500组。同一200条开发验证，未使用test／challenge。']];
gmatrix.getRange('A13').values=[['四个预定checkpoint均已验证；所选500组与训练终点1003组分别保留。COMET／BLEU不改变既定MetricX选点规则。']];
gmatrix.getRange('A11:I11').values=[['C 第1003组',1003,cr.optimizer_updates,ce.metrics.COMET.candidate,ce.metrics.BLEU.candidate,ce.metrics.chrF.candidate,cr.checkpoints.at(-1).valid_MetricX,200,'训练终点，未选']];gmatrix.getRange('A11:I11').format={...body,rowHeight:38};gmatrix.getRange('D11').setNumberFormat('0.00000');gmatrix.getRange('E11:G11').setNumberFormat('0.000');
for(const [cell,value]of [['I7','未选检查点'],['I8','最终所选检查点'],['I10','未选检查点']])gmatrix.getRange(cell).values=[[value]];
gmatrix.getRange('A21').values=[['评分来源：metricx-grpo-c-20260923；c250／c500／c750／c1003逐点报告。逐组明细已覆盖1003组。']];
gmatrix.getRange('A23').values=[['下图保留0／250／500／750／1003验证轨迹；训练曲线每50组汇总，末窗口3组。采样奖励不等于验证质量。']];
gmatrix.getRange('A104:J104').values=[['终点对照（左−右）','COMET差','95%下界','95%上界','BLEU差','95%下界','95%上界','chrF差','95%下界','95%上界']];gmatrix.getRange('A104:J104').format=header;
for(const [row,key]of [[105,'sft'],[106,'deepseek']]){const c=ce.contrasts[key],other=key==='sft'?6:9;gmatrix.getRange(`A${row}:J${row}`).values=[[`C1003 − ${key==='sft'?'B':'DeepSeek'}`,null,...c.COMET.paired_group_bootstrap_95_percent,null,...c.BLEU.paired_group_bootstrap_95_percent,null,...c.chrF.paired_group_bootstrap_95_percent]];for(const [dst,src]of [['B','D'],['E','E'],['H','F']])gmatrix.getRange(`${dst}${row}`).formulas=[[`=${src}11-${src}${other}`]];}
gmatrix.getRange('B105:D106').setNumberFormat('0.00000');gmatrix.getRange('E105:J106').setNumberFormat('0.000');
gdetail.getRange('A1').values=[['GRPO C 完整1003组训练记录']];gdetail.getRange('A2').values=[['训练已完成，965次更新、38组零方差无更新。原日志的未计算项为0，不能解释成测得0；最后一列标明实际梯度计算。']];
const fields=['step','segment_id','optimizer_updates','zero_variance_groups','mean_reward','reward_std','loss','gradient_norm_before_clip','learning_rate','sampling_seconds','reward_seconds','seconds','completion_tokens','caps','empty','max_logp_difference','max_candidate_mean_logp_difference','peak_metal_gb','active_metal_gb','mean_metricx_raw','mean_bleu','mean_diversity','mean_length'];
gdetail.getRange('A755:Y1007').values=grpo.slice(750).map((r,j)=>['C',...fields.map(k=>r[k]),r.optimizer_updates>grpo[j+749].optimizer_updates?'是':'否']);gdetail.getRange('A755:Y1007').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};
gdetail.getRange('F755:I1007').setNumberFormat('0.00000');gdetail.getRange('H755:H1007').setNumberFormat('0.00E+00');gdetail.getRange('J755:J1007').setNumberFormat('0.00E+00');gdetail.getRange('K755:M1007').setNumberFormat('0.000');gdetail.getRange('Q755:R1007').setNumberFormat('0.000000');gdetail.getRange('S755:X1007').setNumberFormat('0.0000');resizeTable(gdetail,'MetricXGRPOPreviewTraining','A4:Y1007');
const gcharts=gmatrix.charts.items;if(gcharts.length!==8)throw new Error('GRPO chart layout differs');
for(const [i,c,v,d,metric]of [[0,'P','Q','R','D'],[1,'T','U','V','E']]){gmatrix.getRange(`${c}109`).values=[['1003']];gmatrix.getRange(`${v}109:${d}109`).formulas=[[`=${metric}11`,`=${metric}9`]];for(const s of gcharts[i].series.items){s.formula=s.formula.replace('$108','$109');s.categoryFormula=s.categoryFormula.replace('$108','$109');}}
const colName=index=>{let out='';for(let n=index+1;n>0;n=Math.floor((n-1)/26))out=String.fromCharCode(65+(n-1)%26)+out;return out;};
for(const [i,col,fn]of [[0,'F','AVERAGE'],[1,'U','AVERAGE'],[2,'I','NONZERO'],[3,'M','AVERAGE'],[4,'S','MAX'],[5,'Q','MAX']]){
 const x=colName(23+i*3),y=colName(24+i*3);for(let w=15;w<21;w++){const row=113+w,first=5+w*50,last=Math.min(1007,first+49),range=`'GRPO训练明细'!${col}${first}:${col}${last}`;gmatrix.getRange(`${x}${row}`).values=[[String(Math.min(1003,(w+1)*50))]];gmatrix.getRange(`${y}${row}`).formulas=[[fn==='NONZERO'?`=AVERAGEIF(${range},">0")`:`=${fn}(${range})`]];}gcharts[i+2].series.items[0].formula=`'GRPO检查点'!$${y}$113:$${y}$133`;gcharts[i+2].series.items[0].categoryFormula=`'GRPO检查点'!$${x}$113:$${x}$133`;
}
const smatrix=wb.worksheets.add('扩大SFT矩阵'),sdetail=wb.worksheets.add('扩大SFT训练明细');
for(const sheet of [smatrix,sdetail]){sheet.showGridLines=false;sheet.getRange('A1:N110').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};sheet.getRange('A:N').format.columnWidth=14;}
smatrix.getRange('A1').values=[['扩大真实语料 SFT']];smatrix.getRange('A1').format.font={name:font,size:17,bold:true};
smatrix.getRange('A2').values=[['fresh从基座训练：原1006条＋筛选后的5457条真实项目文本，共6463条；独立continued分支结果尚未收入本表。']];
smatrix.getRange('A3').values=[['按预定验证loss最低选点。所有翻译指标均覆盖相同200条验证文本，不能用loss下降代替翻译质量对照。']];
smatrix.getRange('A5:L5').values=[['系统','初始化','训练条数','学习率','rank','训练步数','所选步数','验证loss','COMET','BLEU','chrF','选点规则']];smatrix.getRange('A5:L5').format=header;
const metrics=match.aggregate_metrics;
const configs=[['A 原版','基座',0,null,null,0,0,fr.baseline_valid_loss,'base','未训练'],['B 原SFT','基座',1006,original.learning_rate??1e-5,8,1006,1006,original.selected_valid_loss,'original_B','历史1006步'],['小语料 lr5e-6','基座',1006,control.learning_rate,control.rank,control.steps,control.selected_step,control.endpoint_valid_loss,'lr5e6','历史1006步'],['扩大SFT fresh','基座',6463,fr.learning_rate,fr.rank,fr.steps,fr.selected_step,fr.selected_valid_loss,'expanded_fresh','验证loss最低'],['E DeepSeek','API',null,null,null,null,null,null,'deepseek','固定API对照']];
smatrix.getRange('A6:L10').values=configs.map(r=>[...r.slice(0,8),metrics.COMET[r[8]],metrics.BLEU[r[8]],metrics.chrF[r[8]],r[9]]);smatrix.getRange('A6:L10').format={...body,rowHeight:38};smatrix.getRange('A:A').format.columnWidth=26;smatrix.getRange('L:L').format.columnWidth=21;smatrix.getRange('D6:D10').setNumberFormat('0.00E+00');smatrix.getRange('H6:I10').setNumberFormat('0.00000');smatrix.getRange('J6:K10').setNumberFormat('0.000');
smatrix.getRange('A12').values=[['匹配对照均为rank8／最后16层／scale20／lr5e-6／batch1。扩大语料同时增加更新预算，不能单独归因为数据质量。']];
smatrix.getRange('A13').values=[['来源：sft-expanded-expanded_fresh-20260923及matched-control补充报告；真实项目参考与QE筛选均不等于人工认证。']];
smatrix.getRange('A14').values=[['下方柱图为相对DeepSeek的指标差：0表示持平，负数表示该项分数更低；绝对分数见上表。']];
smatrix.getRange('A15:J15').values=[['对照（fresh−右）','COMET差','95%下界','95%上界','BLEU差','95%下界','95%上界','chrF差','95%下界','95%上界']];smatrix.getRange('A15:J15').format=header;
for(const [row,label,key,other,source]of [[16,'小语料lr5e-6','expanded_fresh_minus_lr5e6',8,match],[17,'DeepSeek','expanded_fresh_minus_deepseek',10,match],[18,'原B','expanded_fresh_minus_sft',7,fsum]]){const c=source.contrasts[key];smatrix.getRange(`A${row}:J${row}`).values=[[`fresh − ${label}`,null,...c.COMET.paired_group_bootstrap_95_percent,null,...c.BLEU.paired_group_bootstrap_95_percent,null,...c.chrF.paired_group_bootstrap_95_percent]];for(const [dst,src]of [['B','I'],['E','J'],['H','K']])smatrix.getRange(`${dst}${row}`).formulas=[[`=${src}9-${src}${other}`]];}
smatrix.getRange('B16:D18').setNumberFormat('0.00000');smatrix.getRange('E16:J18').setNumberFormat('0.000');
smatrix.getRange('A19').values=[['21组、2000次配对重采样，seed42，95%描述区间未作多重比较校正。单种子、重复查看验证集，未运行独立test。']];
smatrix.getRange('A20:C20').values=[['训练步数','验证loss','用途']];smatrix.getRange('A20:C20').format=header;
const lossPoints=[{step:0,loss:fr.baseline_valid_loss},...fr.checkpoints];
smatrix.getRange('A21:C28').values=lossPoints.map(r=>[r.step,r.loss,r.step===0?'初始，不参与选点':r.step===fr.selected_step?'所选检查点':'未选检查点']);smatrix.getRange('B21:B28').setNumberFormat('0.00000');smatrix.getRange('C:C').format.columnWidth=18;
smatrix.getRange('E20:H20').values=[['运行记录','数值','运行记录','数值']];smatrix.getRange('E20:H20').format=header;
smatrix.getRange('E21:H25').values=[['监督token',fr.supervised_tokens_seen,'训练token加权loss',fr.training_token_weighted_loss],['训练秒数',fr.training_update_seconds,'训练Metal峰值GB',fr.peak_training_metal_gb],['选中步数',fr.selected_step,'训练终点步数',fr.steps],['输出条数',fr.translations,'达到生成上限',fr.caps],['空译文',fr.empty,'重载loss差',fr.reload_loss_difference]];smatrix.getRange('F22').setNumberFormat('0.0');smatrix.getRange('H21:H22').setNumberFormat('0.00000');smatrix.getRange('H25').setNumberFormat('0.00E+00');
smatrix.getRange('E27').values=[['耗时与内存来自并发运行，不代表独立能效基准。']];smatrix.getRange('E28').values=[['训练窗口100步，末窗口63步；训练loss按监督token加权。']];
sdetail.getRange('A1').values=[['扩大SFT fresh 完整6463步记录']];sdetail.getRange('A2').values=[['仅真实项目语料。K列=loss×监督token，供100步窗口的token加权loss计算；行级loss保留原始记录。']];sdetail.getRange('A3').values=[['峰值与活动内存仅为训练进程Metal内存，耗时受并发影响。学习率固定5e-6，梯度裁剪上限1。']];
sdetail.getRange('A4:K4').values=[['系统','训练步数','条目ID','训练loss','裁剪前梯度范数','每步秒数','完整token','监督token','Metal峰值GB','Metal活动GB','loss×监督token']];sdetail.getRange('A4:K4').format=header;
sdetail.getRange('A5:K6467').values=sft.map(r=>['expanded_fresh',r.step,r.segment_id,r.loss,r.gradient_norm_before_clip,r.seconds,r.complete_tokens,r.supervised_tokens,r.peak_metal_gb,r.active_metal_gb,null]);sdetail.getRange('A5:K6467').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};sdetail.getRange('A:A').format.columnWidth=23;sdetail.getRange('C:C').format.columnWidth=33;sdetail.getRange('D5:F6467').setNumberFormat('0.00000');sdetail.getRange('I5:K6467').setNumberFormat('0.00000');sdetail.getRange('K5:K6467').formulas=sft.map((r,i)=>[`=D${i+5}*H${i+5}`]);sdetail.tables.add('A4:K6467',true,'ExpandedSFTSteps');sdetail.freezePanes.freezeRows(4);
function addChart(type,source,title,position,format){const c=smatrix.charts.add(type,source);c.title=title;c.setPosition(...position);c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.hasLegend=false;c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};c.yAxis={numberFormatCode:format,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};return c;}
smatrix.getRange('X160:AA160').values=[['系统','COMET差','BLEU差','chrF差']];
for(let row=6;row<=10;row++)smatrix.getRange(`X${155+row}:AA${155+row}`).formulas=[[`=A${row}`,`=I${row}-$I$10`,`=J${row}-$J$10`,`=K${row}-$K$10`]];
for(const [metric,col,pos,format]of [['COMET','Y',['A30','G47'],'0.000'],['BLEU','Z',['H30','N47'],'0.0'],['chrF','AA',['A50','G67'],'0.0']])addChart('bar',[smatrix.getRange('X160:X165'),smatrix.getRange(`${col}160:${col}165`)],`${metric}差（系统−DeepSeek）`,pos,format);
addChart('line',[smatrix.getRange('A20:A28'),smatrix.getRange('B20:B28')],'验证loss（按参考token加权）',['H50','N67'],'0.00');
smatrix.getRange('P112:U112').values=[['结束步数','训练加权loss','梯度范数均值','秒／步','Metal峰值GB','窗口步数']];
for(let w=0;w<65;w++){const row=113+w,first=5+w*100,last=Math.min(6467,first+99),r=`'扩大SFT训练明细'!`;smatrix.getRange(`P${row}`).values=[[String(Math.min(6463,(w+1)*100))]];smatrix.getRange(`Q${row}:U${row}`).formulas=[[`=SUM(${r}K${first}:K${last})/SUM(${r}H${first}:H${last})`,`=AVERAGE(${r}E${first}:E${last})`,`=AVERAGE(${r}F${first}:F${last})`,`=MAX(${r}I${first}:I${last})`,`=COUNT(${r}B${first}:B${last})`]];}
for(const [col,title,pos,format]of [['Q','训练loss（100步token加权）',['A70','G87'],'0.00'],['R','裁剪前梯度范数（100步均值）',['H70','N87'],'0.0'],['S','训练耗时（秒／步，100步均值）',['A90','G107'],'0.00'],['T','训练进程Metal峰值（GB）',['H90','N107'],'0.00']]){const chart=addChart('line',[smatrix.getRange('P112:P177'),smatrix.getRange(`${col}112:${col}177`)],title,pos,format);chart.xAxis={tickLabelInterval:5};}
const expectedReview=reviewBefore.map(r=>r.slice());expectedReview[0][18]='C：GRPO最终所选（500组）';
if(JSON.stringify(expectedReview)!==JSON.stringify(review.getRange('A4:T204').values)||JSON.stringify(reviewFormulas)!==JSON.stringify(review.getRange('A4:T204').formulas)||oldDetail!==JSON.stringify(gdetail.getRange('A4:Y754').values))throw new Error('Old review or training values changed');
for(const name of frozenNames)if(fingerprint(name)!==snapshots.get(name))throw new Error('Unrelated sheet changed: '+name);
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:30},summary:'C final and expanded SFT formula scan'});await fs.writeFile(path.join(folder,'cfinal-expanded-formula-scan.ndjson'),scan.ndjson);
for(const [sheet,range,name]of [['逐条对照','S4:V7','review'],['GRPO检查点','A1:J24','grpo-matrix'],['GRPO检查点','A25:N42','grpo-valid'],['GRPO检查点','A45:N62','grpo-training-1'],['GRPO检查点','A65:N82','grpo-training-2'],['GRPO检查点','A85:N106','grpo-training-3'],['GRPO训练明细','A1000:J1007','grpo-detail'],['扩大SFT矩阵','A1:L28','sft-matrix'],['扩大SFT矩阵','A30:N47','sft-charts-1'],['扩大SFT矩阵','A50:N67','sft-charts-2'],['扩大SFT矩阵','A70:N87','sft-charts-3'],['扩大SFT矩阵','A90:N107','sft-charts-4'],['扩大SFT训练明细','A1:K8','sft-detail']])await render(sheet,range,`cfinal-expanded-${name}.png`);
await(await SpreadsheetFile.exportXlsx(wb)).save(stage);
if(digest(await fs.readFile(target))!==priorHash)throw new Error('Workbook changed during staging; user file retained');
await write(path.join(folder,'cfinal-expanded-training-snapshot.json'),{C:grpo,expanded_fresh:sft});
await write(receiptPath,{status:'STAGED',utc:new Date().toISOString(),prior_sha256:priorHash,staged_sha256:digest(await fs.readFile(stage)),sources:sourceReceipts,added_translations:400,grpo_groups:1003,sft_steps:6463,grpo_selected_step:500,fresh_selected_step:fr.selected_step,sheets:wb.worksheets.items.map(s=>s.name),chart_count:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),preserved_unrelated_sheets:frozenNames,builder_sha256:digest(await fs.readFile(fileURLToPath(import.meta.url)))});
console.log(JSON.stringify({status:'STAGED',fresh_selected_step:fr.selected_step,metrics:metrics.COMET,chart_count:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)}));
