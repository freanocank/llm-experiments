import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';

const folder=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(folder,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.grpo-half-lr-staging.xlsx');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const receiptFile=path.join(folder,'workbook-update-receipt.json');
const names=['GRPO学习率对照','GRPO半LR训练','GRPO半LR逐条'];

// The public API cannot restore an imported viewport without changing its
// selection. Preserve only original sheet/book views after the API export.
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
  const backup=path.join(parent,'.backups','grpo-half-lr-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
  await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receiptFile,r);console.log(JSON.stringify(r));process.exit(0);
}
const sourceSHA=digest(await fs.readFile(input));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
const main=wb.worksheets.getItem('逐条对照');
async function render(sheet,range,file){const b=await wb.render({sheetName:sheet,range,scale:1,format:'png'});await fs.writeFile(path.join(folder,file),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--inspect')){
  await render('G与低LR结果','A1:G14','before-summary.png');await render('逐条对照','BD4:BF7','before-main.png');
  await write(path.join(folder,'workbook-before.json'),{source_sha256:sourceSHA,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),append_values:main.getRange('BF4:BF204').values});
  console.log('INSPECTED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --inspect, --stage or --commit');
const before=await read(path.join(folder,'workbook-before.json'));
if(before.source_sha256!==sourceSHA||before.sheets.length!==53||before.charts!==123||names.some(n=>wb.worksheets.items.some(s=>s.name===n))||main.getRange('BF4:BF204').values.flat().some(v=>v!=null&&v!==''))throw Error('Source changed or append range occupied');
const audit=await read(path.join(root,'reports/grpo-low-lr-review-20260927/manual-result-audit.json'));
const report=path.join(root,'reports/strong-sft-grpo-low-lr-20260924');
if(audit.status!=='PASS'||digest(await fs.readFile(path.join(report,'analysis-manifest.json')))!==audit.report_manifest_sha256)throw Error('Report changed');
const rows=await read(path.join(report,'comparison.local.json')),summary=await read(path.join(report,'summary.json'));
const old=await read(path.join(root,'reports/strong-sft-grpo-g-20260924/comparison.local.json'));
const byId=new Map(rows.map(r=>[r.segment_id,r])),byOld=new Map(old.map(r=>[r.segment_id,r]));
const values=main.getRange('A4:BE204').values,formulas=main.getRange('A4:BE204').formulas;
for(const r of values.slice(1)){const x=byId.get(r[10]);if(!x||x.source!==r[1]||x.reference!==r[2])throw Error('Review population differs');}
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:44};
main.getRange('BF4:BF204').copyFrom(main.getRange('BE4:BE204'),'all');main.getRange('BF4').values=[['GRPO半学习率（750组）']];main.getRange('BF5:BF204').values=values.slice(1).map(r=>[byId.get(r[10]).G]);main.getRange('BF:BF').format.columnWidth=38;
const table=main.tables.items.find(t=>t.name==='TranslationReview'),opts=Object.fromEntries(['style','showHeaders','showTotals','showBandedColumns','showFilterButton'].map(k=>[k,table[k]]));table.delete();const wide=main.tables.add('A4:BF204',true,'TranslationReview');for(const[k,v]of Object.entries(opts))if(v!==undefined)wide[k]=v;
main.getRange('BF4').format=header;main.getRange('BF5:BF204').format=body;
const sheets=names.map(n=>wb.worksheets.add(n));for(const sh of sheets)sh.showGridLines=false;
function title(sh,t,sub){sh.getRange('A1').values=[[t]];sh.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};sh.getRange('A2').values=[[sub]];sh.getRange('A2').format={font:{name:font,size:11},rowHeight:27};}
const ss=sheets[0];ss.getRange('A1:G26').format={font:{name:font,size:11,color:'#293647'},rowHeight:28};ss.getRange('A:A').format.columnWidth=30;ss.getRange('B:D').format.columnWidth=15;ss.getRange('E:G').format.columnWidth=24;
title(ss,'GRPO学习率对照','同一200条开发验证；学习率5e-6与2.5e-6，其余设置相同。');ss.getRange('A4:G4').values=[['系统','COMET','BLEU','chrF','选点','训练种子','说明']];ss.getRange('A4:G4').format=header;
const paired=await read(path.join(root,'reports/grpo-low-lr-review-20260927/paired-results.json')),ds=await read(path.join(root,'reports/sft-v2-next-stage-queue-20260924/rank32-deepseek-ten-round-readback.json'));
ss.getRange('A5:G9').values=[...['S','G_original','G_low_lr','DeepSeek_original'].map((k,i)=>[['原SFT','GRPO原学习率','GRPO半学习率','DeepSeek原单轮'][i],...['COMET','BLEU','chrF'].map(m=>paired.aggregate_metrics[m][k]),[6928,250,750,null][i],i<3?42:null,i<3?'按预定规则选点':'固定缓存']),['DeepSeek十轮均值',...['COMET','BLEU','chrF'].map(m=>ds.ten_round_statistics[m].mean),null,null,'全部十轮']];ss.getRange('A5:G9').format={...body,rowHeight:34};ss.getRange('B5:B9').setNumberFormat('0.00000');ss.getRange('C5:D9').setNumberFormat('0.000');
ss.getRange('A11:D11').values=[['半学习率减对照','COMET差','BLEU差','chrF差']];ss.getRange('A11:D11').format=header;ss.getRange('A12:A14').values=[['原SFT'],['原GRPO'],['DeepSeek十轮均值']];ss.getRange('B12:D14').formulas=[5,6,9].map(i=>['=B7-B'+i,'=C7-C'+i,'=D7-D'+i]);ss.getRange('B12:D14').setNumberFormat('0.00000');
ss.getRange('A16:D16').values=[['组数','验证MetricX','验证BLEU','按最低MetricX选中']];ss.getRange('A16:D16').format=header;ss.getRange('A17:D20').values=summary.checkpoints.G.map(c=>[c.step,c.valid_MetricX,c.valid_BLEU,c.step===750?'是':'否']);ss.getRange('B17:C20').setNumberFormat('0.00000');
ss.getRange('A22').values=[['单训练种子、重复开发探索；与原DeepSeek单轮的配对区间跨零，尚未证明稳定领先。']];ss.getRange('A23').values=[['第500组BLEU较高，但按冻结规则保留第750组，未按已见分数改选。']];ss.getRange('A24').values=[['来源：strong-sft-grpo-low-lr-20260924与grpo-low-lr-review-20260927。']];
const train=sheets[1],steps=(await fs.readFile(path.join(root,'runs/2026-09-24_metricx_strong_sft_low_lr_01/logs/train_steps.jsonl'),'utf8')).trim().split('\n').map(JSON.parse);
title(train,'GRPO半学习率训练记录','1003组、4012候选、958次更新；训练奖励不等于验证翻译质量。');train.getRange('A5:I5').values=[['组数','条目ID','训练奖励','裁剪前梯度','更新秒数','MetricX','完成token','Metal峰值GB','实际学习率']];train.getRange('A5:I5').format=header;train.getRange('A6:I1008').values=steps.map(s=>[s.step,s.segment_id,s.mean_reward,s.gradient_norm_before_clip,s.seconds,s.mean_metricx_raw,s.completion_tokens,s.peak_metal_gb,s.learning_rate]);train.getRange('A6:I1008').format={font:{name:font,size:11},rowHeight:23};train.getRange('A:I').format.columnWidth=15;train.getRange('B:B').format.columnWidth=30;train.getRange('C6:F1008').setNumberFormat('0.00000');train.getRange('H6:I1008').setNumberFormat('0.0000000');train.tables.add('A5:I1008',true,'HalfLRTraining');train.freezePanes.freezeRows(5);
train.getRange('K5:O5').values=[['窗口末组','平均训练奖励','平均梯度','平均更新秒数','峰值GB']];train.getRange('K5:O5').format=header;train.getRange('K:O').format.columnWidth=19;
const windows=[];for(let a=1;a<=1003;a+=20)windows.push([a,Math.min(a+19,1003)]);train.getRange('K6:K56').values=windows.map(w=>[w[1]]);train.getRange('L6:O56').formulas=windows.map(([a,b])=>['=AVERAGE(C'+(a+5)+':C'+(b+5)+')','=AVERAGE(D'+(a+5)+':D'+(b+5)+')','=AVERAGE(E'+(a+5)+':E'+(b+5)+')','=MAX(H'+(a+5)+':H'+(b+5)+')']);train.getRange('L6:O56').setNumberFormat('0.00000');
for(const[col,label,start,end,fmt]of [['L','训练奖励：20组均值','Q5','AA22','0.00'],['M','平均裁剪前梯度范数','Q24','AA40','0.0'],['N','平均更新秒数','Q43','AA59','0.00'],['O','训练进程Metal峰值GB','Q62','AA78','0.0']]){const c=train.charts.add('line',[train.getRange('K5:K56'),train.getRange(col+'5:'+col+'56')]);c.title=label;c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.hasLegend=false;c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};c.yAxis={numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};c.series.items[0].fill='#2D5278';c.setPosition(start,end);}
const pair=sheets[2];title(pair,'GRPO学习率逐条对照','H列填写偏好，I列自由评价。DeepSeek逐条使用原固定单轮。');pair.getRange('A4:Q4').values=[['序号','本地化键','英文原文','项目参考','原GRPO','半LR GRPO','DeepSeek','偏好系统','我的评价','原G COMET','半LR COMET','DeepSeek COMET','半LR减原G','半LR减DeepSeek','原SFT','条目ID','分组ID']];pair.getRange('A4:Q4').format=header;pair.getRange('A5:Q204').values=rows.map((r,i)=>[i+1,r.key,r.source,r.reference,byOld.get(r.segment_id).G,r.G,r.deepseek,null,null,byOld.get(r.segment_id).G_COMET,r.G_COMET,r.deepseek_COMET,null,null,r.S,r.segment_id,r.group_id]);pair.getRange('M5:N204').formulas=rows.map((r,i)=>['=K'+(i+5)+'-J'+(i+5),'=K'+(i+5)+'-L'+(i+5)]);pair.getRange('A5:Q204').format={...body,rowHeight:160};pair.getRange('A:A').format.columnWidth=7;pair.getRange('B:B').format.columnWidth=28;pair.getRange('C:G').format.columnWidth=38;pair.getRange('H:H').format.columnWidth=16;pair.getRange('I:I').format.columnWidth=38;pair.getRange('J:N').format.columnWidth=18;pair.getRange('O:O').format.columnWidth=38;pair.getRange('P:Q').format.columnWidth=30;pair.getRange('H5:I204').format.fill='#FFF2CC';pair.getRange('H5:H204').dataValidation={rule:{type:'list',values:['原GRPO','半LR GRPO','DeepSeek','原SFT','并列','均需修改']}};pair.getRange('J5:N204').setNumberFormat('0.00000');rows.forEach((r,i)=>{const texts=[r.source,r.reference,r.G,r.deepseek,r.S,byOld.get(r.segment_id).G];const lines=Math.max(...texts.map(t=>t.split('\n').reduce((n,s)=>n+Math.max(1,Math.ceil([...s].reduce((w,c)=>w+(c.codePointAt(0)>255?14:7),0)/266)),0)));pair.getRange('A'+(i+5)+':Q'+(i+5)).format.rowHeight=Math.min(405,Math.max(160,lines*16+24));});pair.tables.add('A4:Q204',true,'HalfLRReview');pair.freezePanes.freezeRows(4);
if(JSON.stringify(main.getRange('A4:BE204').values)!==JSON.stringify(values)||JSON.stringify(main.getRange('A4:BE204').formulas)!==JSON.stringify(formulas))throw Error('Original main cells changed');
const inspect=await wb.inspect({kind:'table',range:names[0]+'!A4:G14',include:'values,formulas',tableMaxRows:11,tableMaxCols:7,maxChars:2600});await fs.writeFile(path.join(folder,'inspection.ndjson'),inspect.ndjson);
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}});await fs.writeFile(path.join(folder,'formula-scan.ndjson'),scan.ndjson);
for(const[sh,range,file]of [[names[0],'A1:G24','summary.png'],['逐条对照','BE4:BF7','main.png'],[names[1],'A1:I9','train.png'],[names[1],'Q5:AA40','train-curves.png'],[names[1],'Q43:AA78','time-memory.png'],[names[2],'A1:G6','pairs.png'],[names[2],'H4:N7','review.png']])await render(sh,range,file);
await(await SpreadsheetFile.exportXlsx(wb)).save(staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User changed workbook while staging');await preserveOriginalViews();
const r={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,charts:127,sheets:56,appended_columns:['BF'],appended_translations:200,new_review_rows:200,new_manual_columns:['H','I'],training_groups:1003};await write(receiptFile,r);console.log(JSON.stringify(r));
