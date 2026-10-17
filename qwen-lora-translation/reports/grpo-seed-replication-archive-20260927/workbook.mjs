import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';

const folder=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(folder,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.grpo-seed-replication-staging.xlsx');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const receiptFile=path.join(folder,'workbook-update-receipt.json');
const names=['GRPO种子对照','GRPO种子43训练','GRPO种子44训练','GRPO种子逐条'];

// Retain every existing viewport after export; no data or other XML repair.
async function preserveOriginalViews(){
  const old=await JSZip.loadAsync(await fs.readFile(input)),next=await JSZip.loadAsync(await fs.readFile(staged));
  const get=(z,p)=>z.file(p).async('string');
  const attrs=t=>Object.fromEntries([...t.matchAll(/([\w:]+)="([^"]*)"/g)].map(m=>[m[1],m[2]]));
  async function parts(z){
    const rels=new Map([...(await get(z,'xl/_rels/workbook.xml.rels')).matchAll(/<(?:\w+:)?Relationship\b[^>]*>/g)].map(m=>{const a=attrs(m[0]);return[a.Id,path.posix.resolve('/xl',a.Target).slice(1)];}));
    return new Map([...(await get(z,'xl/workbook.xml')).matchAll(/<(?:\w+:)?sheet\b[^>]*>/g)].map(m=>{const a=attrs(m[0]);return[a.sheetId,{part:rels.get(a['r:id']),name:a.name}];}));
  }
  const a=await parts(old),b=await parts(next),pattern=/<x:bookViews\b[\s\S]*?<\/x:bookViews>/;
  const book=await get(old,'xl/workbook.xml'),nb=await get(next,'xl/workbook.xml'),view=book.match(pattern)?.[0];
  if(view)next.file('xl/workbook.xml',pattern.test(nb)?nb.replace(pattern,view):nb.replace(/(<x:workbook\b[^>]*>)/,'$1'+view));
  for(const[id,v]of a){const n=b.get(id);if(!n||v.name!==n.name)throw Error('Old sheet identity changed');
    const p=/<x:sheetViews\b[\s\S]*?<\/x:sheetViews>/,o=await get(old,v.part),t=await get(next,n.part);
    if(!p.test(o)||!p.test(t))throw Error('Missing imported view');next.file(n.part,t.replace(p,o.match(p)[0]));}
  await fs.writeFile(staged,await next.generateAsync({type:'nodebuffer',compression:'DEFLATE',compressionOptions:{level:6}}));
}
if(process.argv.includes('--commit')){
  const r=await read(receiptFile),v=await read(path.join(folder,'workbook-preservation-check.json')),i=await read(path.join(folder,'workbook-visual-check.json'));
  if(r.status!=='STAGED'||v.status!=='PASS'||i.status!=='PASS'||v.staged_sha256!==r.staged_sha256||i.staged_sha256!==r.staged_sha256||v.source_sha256!==r.prior_sha256||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Changed file or incomplete checks');
  const backup=path.join(parent,'.backups','grpo-seed-replication-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
  await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receiptFile,r);console.log(JSON.stringify(r));process.exit(0);
}
const sourceSHA=digest(await fs.readFile(input));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
const main=wb.worksheets.getItem('逐条对照');
async function render(sheet,range,file){const b=await wb.render({sheetName:sheet,range,scale:1,format:'png'});await fs.writeFile(path.join(folder,file),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--inspect')){
  await render('GRPO学习率对照','A1:G14','before-summary.png');await render('逐条对照','BF4:BH7','before-main.png');
  const styles=await wb.inspect({kind:'computedStyle',sheetId:'逐条对照',range:'BF4:BH6',maxChars:3000});await fs.writeFile(path.join(folder,'before-styles.ndjson'),styles.ndjson);
  await write(path.join(folder,'workbook-before.json'),{source_sha256:sourceSHA,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),append_values:main.getRange('BG4:BH204').values});
  console.log('INSPECTED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --inspect, --stage or --commit');
const before=await read(path.join(folder,'workbook-before.json'));
if(before.source_sha256!==sourceSHA||before.sheets.length!==56||before.charts!==127||names.some(n=>wb.worksheets.items.some(s=>s.name===n))||main.getRange('BG4:BH204').values.flat().some(v=>v!=null&&v!==''))throw Error('Source changed or append range occupied');
const aggregate=await read(path.join(root,'reports/grpo-half-lr-replication-queue-20260927/three-seed-manual-audit-20260927.json'));
if(aggregate.status!=='PASS')throw Error('Aggregate audit not passed');
const results=new Map();
for(const seed of [42,43,44]){
  const report=path.join(root,'reports',seed===42?'strong-sft-grpo-low-lr-20260924':`grpo-half-lr-seed${seed}-20260927`);
  const info=aggregate.seeds.find(x=>x.seed===seed);
  if(digest(await fs.readFile(path.join(report,'analysis-manifest.json')))!==info.report_manifest_sha256)throw Error('Report hash changed');
  const rows=await read(path.join(report,'comparison.local.json')),summary=await read(path.join(report,'summary.json'));
  results.set(seed,{rows,summary,byId:new Map(rows.map(r=>[r.segment_id,r]))});
}
const {rows}=results.get(42),byId43=results.get(43).byId,byId44=results.get(44).byId;
const values=main.getRange('A4:BF204').values,formulas=main.getRange('A4:BF204').formulas;
for(const r of values.slice(1)){for(const seed of [42,43,44]){const x=results.get(seed).byId.get(r[10]);if(!x||x.source!==r[1]||x.reference!==r[2]||x.S!==results.get(42).byId.get(r[10]).S||x.deepseek!==results.get(42).byId.get(r[10]).deepseek)throw Error('Review population differs');}}
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:44};
for(const[col,seed,step]of [['BG',43,750],['BH',44,500]]){
  main.getRange(`${col}4:${col}204`).copyFrom(main.getRange('BF4:BF204'),'all');main.getRange(`${col}4`).values=[[`GRPO半LR 种子${seed}（${step}组）`]];
  main.getRange(`${col}5:${col}204`).values=values.slice(1).map(r=>[results.get(seed).byId.get(r[10]).G]);main.getRange(`${col}:${col}`).format.columnWidth=38;
}
const table=main.tables.items.find(t=>t.name==='TranslationReview'),opts=Object.fromEntries(['style','showHeaders','showTotals','showBandedColumns','showFilterButton'].map(k=>[k,table[k]]));table.delete();const wide=main.tables.add('A4:BH204',true,'TranslationReview');for(const[k,v]of Object.entries(opts))if(v!==undefined)wide[k]=v;
main.getRange('BG4:BH4').format=header;main.getRange('BG5:BH204').format=body;
const sheets=names.map(n=>wb.worksheets.add(n));for(const sh of sheets)sh.showGridLines=false;
function title(sh,t,sub){sh.getRange('A1').values=[[t]];sh.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};sh.getRange('A2').values=[[sub]];sh.getRange('A2').format={font:{name:font,size:11},rowHeight:27};}
const ss=sheets[0];ss.getRange('A1:G35').format={font:{name:font,size:11,color:'#293647'},rowHeight:28};ss.getRange('A:A').format.columnWidth=30;ss.getRange('B:D').format.columnWidth=15;ss.getRange('E:F').format.columnWidth=14;ss.getRange('G:G').format.columnWidth=32;
title(ss,'GRPO随机种子对照','同一200条开发验证；同一SFT起点，GRPO学习率2.5e-6。');ss.getRange('A4:G4').values=[['系统','COMET','BLEU','chrF','所选组数','训练种子','说明']];ss.getRange('A4:G4').format=header;
ss.getRange('A5:G5').values=[['原SFT',...['COMET','BLEU','chrF'].map(m=>results.get(44).summary.aggregate_metrics[m].S),6928,42,'SFT步骤；共用起点']];
ss.getRange('A6:G8').values=aggregate.seeds.map(x=>[`GRPO种子${x.seed}`,x.COMET,x.BLEU,x.chrF,x.selected_step,x.seed,'按最低MetricX选点']);
ss.getRange('A9:A12').values=[['三种子均值'],['三种子样本标准差'],['DeepSeek十轮均值'],['DeepSeek原单轮']];
ss.getRange('B9:D10').formulas=[['=AVERAGE(B6:B8)','=AVERAGE(C6:C8)','=AVERAGE(D6:D8)'],['=STDEV(B6:B8)','=STDEV(C6:C8)','=STDEV(D6:D8)']];
ss.getRange('B11:D11').values=[['COMET','BLEU','chrF'].map(m=>aggregate.DeepSeek_ten_round_statistics[m].mean)];ss.getRange('B12:D12').values=[['COMET','BLEU','chrF'].map(m=>results.get(44).summary.aggregate_metrics[m].E)];
ss.getRange('G9:G12').values=[['所有三个种子均保留'],['训练随机性，不是文本误差'],['推理重复，不是重新训练'],['逐条对照及配对区间使用此轮']];ss.getRange('A5:G12').format={...body,rowHeight:36};ss.getRange('B5:B12').setNumberFormat('0.00000');ss.getRange('C5:D12').setNumberFormat('0.000');
ss.getRange('A14:D14').values=[['与DeepSeek十轮均值之差','COMET差','BLEU差','chrF差']];ss.getRange('A14:D14').format=header;ss.getRange('A15:A18').values=[['种子42'],['种子43'],['种子44'],['三种子均值']];ss.getRange('B15:D18').formulas=[6,7,8,9].map(r=>['=B'+r+'-B$11','=C'+r+'-C$11','=D'+r+'-D$11']);ss.getRange('B15:D18').setNumberFormat('0.00000');
ss.getRange('A20:E20').values=[['训练种子','COMET P10','低于0.7条数','低于0.8条数','格式风险条数']];ss.getRange('A20:E20').format=header;ss.getRange('A21:E23').values=aggregate.seeds.map(x=>[x.seed,x.COMET_p10,x.COMET_below_0p7,x.COMET_below_0p8,x.format_risk_records]);ss.getRange('B21:B23').setNumberFormat('0.00000');
for(const[r,t]of [[25,'仅种子44同时超过DeepSeek十轮COMET和BLEU均值；仍未证明稳定领先。'],[26,'种子44相对原DeepSeek单轮的COMET、BLEU、chrF配对区间均跨零。'],[27,'3次共用同一200条验证文本，不是600条独立样本；最终test/challenge未使用。'],[28,'低分计数和格式风险只用于定位复核条目，不等于人工确认的错误率。'],[30,'来源：三种子最终汇总、各组完整200条评分，以及DeepSeek十轮缓存。'],[31,'对应实验：seed42/43/44；各1003训练组、4012候选；半学习率同预算。']])ss.getRange('A'+r).values=[[t]];
for(const[seed,train]of [[43,sheets[1]],[44,sheets[2]]]){
  const summary=results.get(seed).summary,steps=(await fs.readFile(path.join(root,`runs/2026-09-27_metricx_half_lr_seed${seed}_train_01/logs/train_steps.jsonl`),'utf8')).trim().split('\n').map(JSON.parse);
  if(steps.length!==1003||steps.some((s,i)=>s.step!==i+1))throw Error('Training sequence differs');
  title(train,`GRPO种子${seed}训练记录`,`1003组、4012候选、${summary.results.G.optimizer_updates}次更新；训练奖励不等于验证翻译质量。`);
  train.getRange('A5:I5').values=[['组数','条目ID','训练奖励','裁剪前梯度','更新秒数','MetricX','完成token','Metal峰值GB','实际学习率']];train.getRange('A5:I5').format=header;train.getRange('A6:I1008').values=steps.map(s=>[s.step,s.segment_id,s.mean_reward,s.gradient_norm_before_clip,s.seconds,s.mean_metricx_raw,s.completion_tokens,s.peak_metal_gb,s.learning_rate]);train.getRange('A6:I1008').format={font:{name:font,size:11},rowHeight:23};train.getRange('A:I').format.columnWidth=15;train.getRange('B:B').format.columnWidth=30;train.getRange('C6:F1008').setNumberFormat('0.00000');train.getRange('H6:I1008').setNumberFormat('0.0000000');train.tables.add('A5:I1008',true,`Seed${seed}Training`);train.freezePanes.freezeRows(5);
  train.getRange('K5:O5').values=[['窗口末组','平均训练奖励','平均梯度','平均更新秒数','峰值GB']];train.getRange('K5:O5').format=header;train.getRange('K:O').format.columnWidth=19;
  const windows=[];for(let a=1;a<=1003;a+=20)windows.push([a,Math.min(a+19,1003)]);train.getRange('K6:K56').values=windows.map(w=>[w[1]]);train.getRange('L6:O56').formulas=windows.map(([a,b])=>['=AVERAGE(C'+(a+5)+':C'+(b+5)+')','=AVERAGE(D'+(a+5)+':D'+(b+5)+')','=AVERAGE(E'+(a+5)+':E'+(b+5)+')','=MAX(H'+(a+5)+':H'+(b+5)+')']);train.getRange('L6:O56').setNumberFormat('0.00000');
  for(const[col,label,start,end,fmt]of [['L','训练奖励：20组均值','Q5','AA22','0.00'],['M','平均裁剪前梯度范数','Q24','AA40','0.0'],['N','平均更新秒数','Q43','AA59','0.00'],['O','训练进程Metal峰值GB','Q62','AA78','0.0']]){const c=train.charts.add('line',[train.getRange('K5:K56'),train.getRange(col+'5:'+col+'56')]);c.title=label;c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.hasLegend=false;c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};c.yAxis={numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};c.series.items[0].fill='#2D5278';c.setPosition(start,end);}
}
const pair=sheets[3];title(pair,'GRPO种子逐条对照','I列填写偏好，J列自由评价。DeepSeek逐条使用原固定单轮。');pair.getRange('A4:S4').values=[['序号','本地化键','英文原文','项目参考','种子42译文','种子43译文','种子44译文','DeepSeek','偏好系统','我的评价','种子42 COMET','种子43 COMET','种子44 COMET','DeepSeek COMET','44减DeepSeek','44减43','原SFT','条目ID','分组ID']];pair.getRange('A4:S4').format=header;
pair.getRange('A5:S204').values=rows.map((r,i)=>[i+1,r.key,r.source,r.reference,r.G,byId43.get(r.segment_id).G,byId44.get(r.segment_id).G,r.deepseek,null,null,r.G_COMET,byId43.get(r.segment_id).G_COMET,byId44.get(r.segment_id).G_COMET,r.deepseek_COMET,null,null,r.S,r.segment_id,r.group_id]);pair.getRange('O5:P204').formulas=rows.map((r,i)=>['=M'+(i+5)+'-N'+(i+5),'=M'+(i+5)+'-L'+(i+5)]);pair.getRange('A5:S204').format={...body,rowHeight:160};pair.getRange('A:A').format.columnWidth=7;pair.getRange('B:B').format.columnWidth=28;pair.getRange('C:H').format.columnWidth=38;pair.getRange('I:I').format.columnWidth=16;pair.getRange('J:J').format.columnWidth=38;pair.getRange('K:P').format.columnWidth=18;pair.getRange('Q:Q').format.columnWidth=38;pair.getRange('R:S').format.columnWidth=30;pair.getRange('I5:J204').format.fill='#FFF2CC';pair.getRange('I5:I204').dataValidation={rule:{type:'list',values:['种子42','种子43','种子44','DeepSeek','原SFT','并列','均需修改']}};pair.getRange('K5:P204').setNumberFormat('0.00000');
rows.forEach((r,i)=>{const texts=[r.source,r.reference,r.G,r.deepseek,r.S,byId43.get(r.segment_id).G,byId44.get(r.segment_id).G];const lines=Math.max(...texts.map(t=>t.split('\n').reduce((n,s)=>n+Math.max(1,Math.ceil([...s].reduce((w,c)=>w+(c.codePointAt(0)>255?14:7),0)/266)),0)));pair.getRange('A'+(i+5)+':S'+(i+5)).format.rowHeight=Math.min(405,Math.max(160,lines*16+24));});pair.tables.add('A4:S204',true,'SeedReplicationReview');pair.freezePanes.freezeRows(4);
if(JSON.stringify(main.getRange('A4:BF204').values)!==JSON.stringify(values)||JSON.stringify(main.getRange('A4:BF204').formulas)!==JSON.stringify(formulas))throw Error('Original main cells changed');
const inspect=await wb.inspect({kind:'table',range:names[0]+'!A4:G18',include:'values,formulas',tableMaxRows:15,tableMaxCols:7,maxChars:3500});await fs.writeFile(path.join(folder,'inspection.ndjson'),inspect.ndjson);
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}});await fs.writeFile(path.join(folder,'formula-scan.ndjson'),scan.ndjson);
for(const[sh,range,file]of [[names[0],'A1:G18','summary.png'],[names[0],'A20:G31','limits.png'],['逐条对照','BF4:BH7','main.png'],[names[1],'A1:I9','train43.png'],[names[1],'Q5:AA40','curves43.png'],[names[1],'Q43:AA78','time43.png'],[names[2],'A1:I9','train44.png'],[names[2],'Q5:AA40','curves44.png'],[names[2],'Q43:AA78','time44.png'],[names[3],'A1:H6','pairs.png'],[names[3],'I4:P7','review.png']])await render(sh,range,file);
await(await SpreadsheetFile.exportXlsx(wb)).save(staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User changed workbook while staging');await preserveOriginalViews();
const r={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,charts:135,sheets:60,appended_columns:['BG','BH'],appended_translations:400,new_review_rows:200,new_manual_columns:['I','J'],training_groups_per_seed:1003};await write(receiptFile,r);console.log(JSON.stringify(r));
