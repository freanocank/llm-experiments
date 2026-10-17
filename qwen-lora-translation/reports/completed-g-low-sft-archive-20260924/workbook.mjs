import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {SpreadsheetFile, FileBlob} from '@oai/artifact-tool';
import JSZip from 'jszip';

const queue=path.dirname(fileURLToPath(import.meta.url)), root=path.resolve(queue,'../..');
const folder=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(folder,'实验记录与译文评价.xlsx'), staged=path.join(folder,'.g-low-sft-staging.xlsx');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=async(p,v)=>fs.writeFile(p,JSON.stringify(v,null,2)+'\n');
const receiptPath=path.join(queue,'workbook-update-receipt.json');
const added=['G与低LR结果','G训练记录','低LR SFT训练','G与低LR逐条'];

async function preserveOriginalViews() {
  const before=await JSZip.loadAsync(await fs.readFile(input)), after=await JSZip.loadAsync(await fs.readFile(staged));
  const get=(z,p)=>z.file(p).async('string');
  const attrs=t=>Object.fromEntries([...t.matchAll(/([\w:]+)="([^"]*)"/g)].map(m=>[m[1],m[2]]));
  async function parts(z) {
    const rels=new Map([...(await get(z,'xl/_rels/workbook.xml.rels')).matchAll(/<(?:\w+:)?Relationship\b[^>]*>/g)].map(m=>{const a=attrs(m[0]);return[a.Id,path.posix.resolve('/xl',a.Target).slice(1)];}));
    return new Map([...(await get(z,'xl/workbook.xml')).matchAll(/<(?:\w+:)?sheet\b[^>]*>/g)].map(m=>{const a=attrs(m[0]);return[a.sheetId,{part:rels.get(a['r:id']),name:a.name}];}));
  }
  const oldParts=await parts(before),newParts=await parts(after);
  const oldBook=await get(before,'xl/workbook.xml');let newBook=await get(after,'xl/workbook.xml');
  const pattern=/<x:bookViews\b[\s\S]*?<\/x:bookViews>/, oldView=oldBook.match(pattern)?.[0];
  if(oldView)after.file('xl/workbook.xml',pattern.test(newBook)?newBook.replace(pattern,oldView):newBook.replace('<x:sheets>',oldView+'<x:sheets>'));
  for(const [id,old] of oldParts){const next=newParts.get(id);if(!next||next.name!==old.name)throw Error('Worksheet identity changed');
    const source=await get(before,old.part),dest=await get(after,next.part),p=/<x:sheetViews\b[\s\S]*?<\/x:sheetViews>/;
    const view=source.match(p)?.[0];if(!view||!p.test(dest))throw Error('Sheet view unavailable');
    after.file(next.part,dest.replace(p,view));}
  await fs.writeFile(staged,await after.generateAsync({type:'nodebuffer',compression:'DEFLATE',compressionOptions:{level:6}}));
}

if(process.argv.includes('--commit')) {
  const receipt=await read(receiptPath), verification=await read(path.join(queue,'workbook-preservation-check.json'));
  const visual=await read(path.join(queue,'workbook-visual-check.json'));
  if(receipt.status!=='STAGED'||verification.status!=='PASS'||visual.status!=='PASS'||
    visual.staged_sha256!==receipt.staged_sha256||verification.source_sha256!==receipt.prior_sha256||
    verification.staged_sha256!==receipt.staged_sha256||digest(await fs.readFile(input))!==receipt.prior_sha256||
    digest(await fs.readFile(staged))!==receipt.staged_sha256)throw Error('Changed source or incomplete verification');
  const backup=path.join(folder,'.backups','g-low-sft-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
  await fs.mkdir(path.dirname(backup),{recursive:true});await fs.copyFile(input,backup,1);await fs.rename(staged,input);
  Object.assign(receipt,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});
  await write(receiptPath,receipt);console.log(JSON.stringify(receipt));process.exit(0);
}

const sourceHash=digest(await fs.readFile(input));
const fixSaved=process.argv.includes('--finalize-staged-visual-fix');
const renderSaved=process.argv.includes('--render-staged')||fixSaved;
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(renderSaved?staged:input));
const review=wb.worksheets.getItem('逐条对照');
async function render(sheet,range,file){const b=await wb.render({sheetName:sheet,range,scale:1,format:'png'});await fs.writeFile(path.join(queue,file),new Uint8Array(await b.arrayBuffer()));}
const views=[['逐条对照','BB4:BE7','main-after.png'],
  [added[0],'A1:G14','scores-after.png'],[added[0],'A16:G24','selection-after.png'],
  [added[0],'A27:H44','comet-after.png'],[added[0],'A46:H63','bleu-after.png'],[added[0],'A65:H82','chrf-after.png'],
  [added[1],'A1:I9','g-steps-after.png'],[added[1],'K5:O10','g-windows-after.png'],
  [added[1],'Q5:AA40','g-curves-after.png'],[added[1],'Q43:AA78','g-memory-time-after.png'],
  [added[2],'A1:I9','sft-steps-after.png'],[added[2],'K5:O10','sft-windows-after.png'],
  [added[2],'Q5:AA40','sft-curves-after.png'],[added[2],'Q43:AA78','sft-memory-time-after.png'],
  [added[3],'A1:E6','pairs-source-after.png'],[added[3],'F4:K6','pairs-review-after.png'],
  [added[3],'L4:T9','pairs-scores-after.png']];
if(process.argv.includes('--inspect')) {
  await render('逐条对照','BA4:BC7','main-before.png');
  await render('v2容量对照','A1:I9','style-before.png');
  const record={source_sha256:sourceHash,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),
    headers:review.getRange('AY4:BE4').values,append_values:review.getRange('BC4:BE204').values};
  await write(path.join(queue,'workbook-before.json'),record);console.log(JSON.stringify({...record,append_values:undefined,sheets:record.sheets.length}));process.exit(0);
}
if(fixSaved){
  const receipt=await read(receiptPath);
  if(receipt.status!=='STAGED'||receipt.staged_sha256!==digest(await fs.readFile(staged))||receipt.prior_sha256!==sourceHash)throw Error('Staged file or original changed');
  await fs.copyFile(staged,path.join(queue,'stage-02-before-visual-fix.xlsx.bak'),1);
  await fs.copyFile(receiptPath,path.join(queue,'stage-02-before-visual-fix-receipt.json'),1);
  const sh=wb.worksheets.getItem(added[0]);
  // Auto-scaled bar baselines exaggerated very small differences. Keep the
  // exact six-row score table; all eight new training curves remain editable.
  sh.charts.deleteAll();sh.getRange('A27:H85').clear({applyTo:'all'});
  await render(added[0],'A1:G24','scores-final.png');
  await(await SpreadsheetFile.exportXlsx(wb)).save(staged);
  await preserveOriginalViews();
  receipt.staged_sha256=digest(await fs.readFile(staged));
  receipt.chart_count=wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0);
  receipt.visual_correction='Removed three auto-scaled bars; exact score table retained; eight training curves retained';
  await write(receiptPath,receipt);console.log(JSON.stringify(receipt));process.exit(0);
}
if(renderSaved){for(const v of views)await render(...v);console.log('RENDERED_STAGED');process.exit(0);}
if(!process.argv.includes('--stage'))throw Error('Use --inspect, --stage, --render-staged or --commit');
const before=await read(path.join(queue,'workbook-before.json'));
if(before.source_sha256!==sourceHash||before.sheets.length!==49||before.charts!==115||wb.worksheets.items.some(s=>added.includes(s.name)))throw Error('Source workbook changed');
if(review.getRange('BC4:BE204').values.flat().some(v=>v!=null&&v!==''))throw Error('Append range occupied');
const g=await read(path.join(root,'reports/strong-sft-grpo-g-20260924/summary.json'));
const gr=await read(path.join(root,'reports/strong-sft-grpo-g-20260924/comparison.local.json'));
const low=await read(path.join(root,'reports/sft-v2-low-lr-20260924/summary.json'));
const lr=await read(path.join(root,'reports/sft-v2-low-lr-20260924/comparison.local.json'));
const audit=await read(path.join(root,'reports/grpo-low-lr-queue-20260924/cpu-preflight.json'));
if(audit.status!=='PASS'||audit.old_G_audit.status!=='PASS'||audit.low_lr_SFT_audit.status!=='PASS')throw Error('Source audit missing');
for(const [rel,hash] of [
 ['reports/strong-sft-grpo-g-20260924/analysis-manifest.json',audit.old_G_audit.analysis_manifest_sha256],
 ['reports/sft-v2-low-lr-20260924/analysis-manifest.json',audit.low_lr_SFT_audit.report_manifest_sha256]])
 if(digest(await fs.readFile(path.join(root,rel)))!==hash)throw Error('Audited source changed');
const byG=new Map(gr.map(r=>[r.segment_id,r])), byLow=new Map(lr.map(r=>[r.segment_id,r]));
const oldValues=review.getRange('A4:BB204').values,oldFormulas=review.getRange('A4:BB204').formulas;
for(const row of oldValues.slice(1)){const a=byG.get(row[10]),b=byLow.get(row[10]);if(!a||!b||row[1]!==a.source||row[2]!==a.reference||a.source!==b.source||a.reference!==b.reference)throw Error('Review identity mismatch');}
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
const header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:44};
for(const [col,key,label,map] of [['BC','G','较强SFT后GRPO G（250组）',byG],['BD','low_lr_1p25','低LR SFT 1.25轮（观察）',byLow],['BE','low_lr_1p5','低LR SFT 1.5轮（观察）',byLow]]){
  review.getRange(col+'4:'+col+'204').copyFrom(review.getRange('BB4:BB204'),'all');
  review.getRange(col+'4').values=[[label]];review.getRange(col+'4').format={...header,rowHeight:review.getRange('A4').format.rowHeight};
  review.getRange(col+'5:'+col+'204').values=oldValues.slice(1).map(r=>[map.get(r[10])[key]]);
  review.getRange(col+'5:'+col+'204').format=body;review.getRange(col+':'+col).format.columnWidth=38;
}
const table=review.tables.items.find(t=>t.name==='TranslationReview');if(!table)throw Error('Review table absent');
const options=Object.fromEntries(['style','showHeaders','showTotals','showBandedColumns','showFilterButton'].map(k=>[k,table[k]]));
table.delete();const wide=review.tables.add('A4:BE204',true,'TranslationReview');for(const[k,v]of Object.entries(options))if(v!==undefined)wide[k]=v;
const sheets=added.map(n=>wb.worksheets.add(n));for(const sh of sheets){sh.showGridLines=false;}
function base(sh,title,subtitle){sh.getRange('A1').values=[[title]];sh.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};sh.getRange('A2').values=[[subtitle]];sh.getRange('A2').format={font:{name:font,size:11,color:'#293647'},rowHeight:26};}
function chart(sh,kind,ranges,title,start,end,fmt){const c=sh.charts.add(kind,ranges.map(r=>sh.getRange(r)));c.title=title;c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.hasLegend=false;c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};c.yAxis={numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};c.series.items.forEach(s=>s.fill='#2D5278');c.setPosition(start,end);}
const summary=sheets[0];summary.getRange('A1:H85').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};summary.getRange('A:A').format.columnWidth=30;summary.getRange('B:D').format.columnWidth=14;summary.getRange('E:E').format.columnWidth=17;summary.getRange('F:G').format.columnWidth=25;summary.getRange('H:H').format.columnWidth=14;
base(summary,'较强SFT后GRPO与低学习率续训','同一200条开发验证。原始单轮与十轮均值分开；新SFT节点为观察结果。');
summary.getRange('A4:G4').values=[['系统','COMET','BLEU','chrF','选点步数','角色','选择规则']];summary.getRange('A4:G4').format=header;
const rows=[['原SFT 1轮',...['COMET','BLEU','chrF'].map(m=>low.aggregate_metrics[m].epoch_1p0),6928,'正式SFT选点','最低验证loss'],
 ['G 原学习率',...['COMET','BLEU','chrF'].map(m=>g.aggregate_metrics[m].G),250,'正式GRPO选点','最低MetricX'],
 ['低LR SFT 1.25轮',...['COMET','BLEU','chrF'].map(m=>low.aggregate_metrics[m].low_lr_1p25),8660,'观察端点','未被原规则选中'],
 ['低LR SFT 1.5轮',...['COMET','BLEU','chrF'].map(m=>low.aggregate_metrics[m].low_lr_1p5),10392,'观察端点','未被原规则选中'],
 ['DeepSeek 原单轮',...['COMET','BLEU','chrF'].map(m=>low.aggregate_metrics[m].deepseek_original),null,'固定译文对照','原缓存'],
 ['DeepSeek 十轮均值',0.8462743439972401,46.52903088768951,55.26335812341712,null,'重复测量均值','十轮均保留']];
summary.getRange('A5:G10').values=rows;summary.getRange('A5:G10').format={...body,rowHeight:32};summary.getRange('B5:B10').setNumberFormat('0.00000');summary.getRange('C5:D10').setNumberFormat('0.000');summary.getRange('E5:E10').setNumberFormat('#,##0');
summary.getRange('A12').values=[['G提高COMET而BLEU稍降；低LR SFT 1.5轮提高BLEU但COMET下降。']];
summary.getRange('A13').values=[['单种子、重复开发探索，尚无稳定双指标领先证据。最终test/challenge未使用。']];
summary.getRange('A14').values=[['来源：strong-sft-grpo-g-20260924、sft-v2-low-lr-20260924完整结果与独立审计。']];
summary.getRange('A16:D16').values=[['SFT选点','验证loss','步数','选中']];summary.getRange('A16:D16').format=header;
summary.getRange('A17:D19').values=low.result.checkpoints.map(c=>[c.epoch+'轮',c.loss,c.step,c.step===low.result.selected_step?'是':'否']);summary.getRange('B17:B19').setNumberFormat('0.00000');
summary.getRange('E16:G16').values=[['G节点','MetricX（越低越好）','选中']];summary.getRange('E16:G16').format=header;
summary.getRange('E17:G20').values=g.checkpoints.G.map(c=>[c.step,c.valid_MetricX,c.step===250?'是':'否']);summary.getRange('F17:F20').setNumberFormat('0.00000');
summary.getRange('A22:D22').values=[['1.5轮减原SFT','COMET差','BLEU差','chrF差']];summary.getRange('A22:D22').format=header;
summary.getRange('A23').values=[['同一200条']];summary.getRange('B23:D23').formulas=[['=B8-B5','=C8-C5','=D8-D5']];summary.getRange('B23:D23').setNumberFormat('0.00000');
for(const[col,title,start,end,fmt]of [['B','完整200条COMET','A27','H44','0.000'],['C','完整200条BLEU','A46','H63','0.0'],['D','完整200条chrF','A65','H82','0.0']])chart(summary,'bar',['A4:A10',col+'4:'+col+'10'],title,start,end,fmt);

const jsonl=async p=>(await fs.readFile(p,'utf8')).trim().split('\n').map(JSON.parse);
const gsteps=await jsonl(path.join(root,'runs/2026-09-24_metricx_strong_sft_grpo_g_01/logs/train_steps.jsonl'));
const ssteps=await jsonl(path.join(root,'reports/sft-v2-low-lr-progress-20260924-final/train_steps_snapshot.jsonl'));
for(const [sh,data,isG]of [[sheets[1],gsteps,true],[sheets[2],ssteps,false]]){
 const count=data.length,last=count+5;
 base(sh,isG?'G完整训练记录':'低LR SFT完整训练记录',isG?'1003组、4012候选；训练奖励不等于验证翻译质量。':'前6928步继承，后3464步学习率1e-6；时间不等于本次墙钟耗时。');
 sh.getRange('A3').values=[['来源：'+(isG?'2026-09-24_metricx_strong_sft_grpo_g_01训练日志':'sft-v2-low-lr-progress-20260924-final完整日志')]];
 sh.getRange('A5:I5').values=[isG?['组数','条目ID','训练奖励','裁剪前梯度','更新秒数','MetricX','完成token','Metal峰值GB','实际学习率']:['步数','条目ID','训练loss','裁剪前梯度','更新秒数','序列token','监督token','Metal峰值GB','Metal活动GB']];
 sh.getRange('A5:I5').format=header;sh.getRange('A6:I'+last).values=data.map(s=>[s.step,s.segment_id,isG?s.mean_reward:s.loss,s.gradient_norm_before_clip,s.seconds,isG?s.mean_metricx_raw:s.complete_tokens,isG?s.completion_tokens:s.supervised_tokens,s.peak_metal_gb,isG?s.learning_rate:s.active_metal_gb]);
 sh.getRange('A6:I'+last).format={font:{name:font,size:11,color:'#293647'},rowHeight:23};sh.getRange('A:I').format.columnWidth=15;sh.getRange('B:B').format.columnWidth=30;
 sh.getRange('C6:F'+last).setNumberFormat('0.00000');sh.getRange('H6:I'+last).setNumberFormat(isG?'0.0000000':'0.000');
 sh.tables.add('A5:I'+last,true,isG?'StrongGTraining':'LowLRSFTTraining');sh.freezePanes.freezeRows(5);
 const size=isG?20:100, windows=[];for(let i=0;i<count;i+=size)windows.push([i+1,Math.min(i+size,count)]);
 const end=windows.length+5;sh.getRange('K5:O5').values=[['窗口末步',isG?'平均训练奖励':'加权训练loss','平均梯度','平均更新秒数','峰值GB']];sh.getRange('K5:O5').format=header;sh.getRange('K:O').format.columnWidth=19;
 sh.getRange('K6:K'+end).values=windows.map(w=>[w[1]]);
 sh.getRange('L6:O'+end).formulas=windows.map(([a,b])=>{const lo=a+5,hi=b+5;return[isG?'=AVERAGE(C'+lo+':C'+hi+')':'=SUMPRODUCT(C'+lo+':C'+hi+',G'+lo+':G'+hi+')/SUM(G'+lo+':G'+hi+')','=AVERAGE(D'+lo+':D'+hi+')','=AVERAGE(E'+lo+':E'+hi+')','=MAX(H'+lo+':H'+hi+')'];});
 sh.getRange('L6:O'+end).setNumberFormat('0.00000');
 for(const[col,title,start,stop,fmt]of [['L',isG?'训练奖励：20组均值':'训练loss：100步token加权','Q5','AA22','0.00'],['M','平均裁剪前梯度范数','Q24','AA40','0.0'],['N','平均更新秒数','Q43','AA59','0.00'],['O','训练进程Metal峰值GB','Q62','AA78','0.0']])chart(sh,'line',['K5:K'+end,col+'5:'+col+end],title,start,stop,fmt);
}
const pairs=sheets[3];base(pairs,'原文与G、低LR SFT译文对照','J列填写偏好，K列自由评价。DeepSeek逐条使用原固定单轮。');
pairs.getRange('A4:T4').values=[['序号','本地化键','英文原文','项目参考','原SFT','G','低LR 1.25轮','低LR 1.5轮','DeepSeek','偏好系统','我的评价','SFT COMET','G COMET','1.25 COMET','1.5 COMET','DeepSeek COMET','G减SFT','1.5减SFT','条目ID','分组ID']];pairs.getRange('A4:T4').format=header;
pairs.getRange('A5:T204').values=gr.map((r,i)=>{const l=byLow.get(r.segment_id);return[i+1,r.key,r.source,r.reference,r.S,r.G,l.low_lr_1p25,l.low_lr_1p5,r.deepseek,null,null,r.S_COMET,r.G_COMET,l.low_lr_1p25_COMET,l.low_lr_1p5_COMET,r.deepseek_COMET,null,null,r.segment_id,r.group_id];});
pairs.getRange('Q5:R204').formulas=gr.map((r,i)=>['=M'+(i+5)+'-L'+(i+5),'=O'+(i+5)+'-L'+(i+5)]);
pairs.getRange('A5:T204').format={...body,rowHeight:130};pairs.getRange('A:A').format.columnWidth=7;pairs.getRange('B:B').format.columnWidth=28;pairs.getRange('C:I').format.columnWidth=38;pairs.getRange('J:J').format.columnWidth=16;pairs.getRange('K:K').format.columnWidth=38;pairs.getRange('L:R').format.columnWidth=18;pairs.getRange('S:T').format.columnWidth=30;
pairs.getRange('J5:K204').format.fill='#FFF2CC';pairs.getRange('J5:J204').dataValidation={rule:{type:'list',values:['原SFT','G','低LR 1.25轮','低LR 1.5轮','DeepSeek','并列','均需修改']}};pairs.getRange('L5:R204').setNumberFormat('0.00000');
gr.forEach((r,i)=>{const l=byLow.get(r.segment_id),texts=[r.source,r.reference,r.S,r.G,r.deepseek,l.low_lr_1p25,l.low_lr_1p5];const lines=Math.max(...texts.map(t=>t.split('\n').reduce((n,s)=>n+Math.max(1,Math.ceil([...s].reduce((w,c)=>w+(c.codePointAt(0)>255?14:7),0)/266)),0)));pairs.getRange('A'+(i+5)+':T'+(i+5)).format.rowHeight=Math.min(405,Math.max(130,lines*16+24));});
pairs.tables.add('A4:T204',true,'StrongGLowSFTReview');pairs.freezePanes.freezeRows(4);
if(JSON.stringify(review.getRange('A4:BB204').values)!==JSON.stringify(oldValues)||JSON.stringify(review.getRange('A4:BB204').formulas)!==JSON.stringify(oldFormulas))throw Error('Old review cells changed');
const inspection=await wb.inspect({kind:'table',range:added[0]+'!A4:G10',include:'values,formulas',tableMaxRows:7,tableMaxCols:7,maxChars:3200});
await fs.writeFile(path.join(queue,'scores-inspection.ndjson'),inspection.ndjson);
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}});
await fs.writeFile(path.join(queue,'formula-scan.ndjson'),scan.ndjson);
for(const v of views)await render(...v);
console.log(JSON.stringify({stage:'export_started',heap_gb:process.memoryUsage().heapUsed/1e9}));
await(await SpreadsheetFile.exportXlsx(wb)).save(staged);
if(digest(await fs.readFile(input))!==sourceHash)throw Error('User changed source while staging');
await preserveOriginalViews();
const receipt={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceHash,staged_sha256:digest(await fs.readFile(staged)),new_sheets:added,appended_columns:'BC:BE',candidate_translations:600,manual_review_rows:200,new_manual_columns:['J','K'],chart_count:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),g_steps:gsteps.length,sft_steps:ssteps.length,source_audit_sha256:digest(await fs.readFile(path.join(root,'reports/grpo-low-lr-queue-20260924/cpu-preflight.json')))};
await write(receiptPath,receipt);console.log(JSON.stringify(receipt));
