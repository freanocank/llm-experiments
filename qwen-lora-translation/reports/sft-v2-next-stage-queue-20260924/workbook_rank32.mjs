import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {SpreadsheetFile, FileBlob} from '@oai/artifact-tool';
import JSZip from 'jszip';

const queue = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(queue, '../..');
const folder = path.join(root, 'reports/workbook-2026-09-22/outputs/export-04');
const input = path.join(folder, '实验记录与译文评价.xlsx');
const staged = path.join(folder, '.rank32-completion-staging.xlsx');
const receiptPath = path.join(queue, 'rank32-workbook-update-receipt.json');
const digest = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const read = async p => JSON.parse(await fs.readFile(p, 'utf8'));
const write = async (p, v) => fs.writeFile(p, JSON.stringify(v, null, 2) + '\n');

// Artifact Tool authors the cells, tables, and charts. Its documented API has
// no active-tab setter, so retain the original view XML after export only.
async function preserveOriginalViews() {
  const before = await JSZip.loadAsync(await fs.readFile(input));
  const after = await JSZip.loadAsync(await fs.readFile(staged));
  const get = (zip, part) => zip.file(part).async('string');
  const attrs = text => Object.fromEntries([...text.matchAll(/([\w:]+)="([^"]*)"/g)]
    .map(m => [m[1], m[2]]));
  const sheetParts = async zip => {
    const rels = new Map([...((await get(zip, 'xl/_rels/workbook.xml.rels'))
      .matchAll(/<(?:\w+:)?Relationship\b[^>]*>/g))].map(m => {
        const a = attrs(m[0]);
        return [a.Id, path.posix.resolve('/xl', a.Target).slice(1)];
      }));
    return new Map([...((await get(zip, 'xl/workbook.xml'))
      .matchAll(/<(?:\w+:)?sheet\b[^>]*>/g))].map(m => {
        const a = attrs(m[0]);
        return [a.sheetId, {part: rels.get(a['r:id']), name: a.name}];
      }));
  };
  const oldParts = await sheetParts(before), newParts = await sheetParts(after);
  const originalBook = await get(before, 'xl/workbook.xml');
  let exportedBook = await get(after, 'xl/workbook.xml');
  const bookViews = /<x:bookViews\b[\s\S]*?<\/x:bookViews>/;
  const originalViews = originalBook.match(bookViews)?.[0];
  if (originalViews) {
    if (!exportedBook.includes('<x:sheets>')) throw new Error('Unknown workbook XML namespace');
    exportedBook = bookViews.test(exportedBook) ? exportedBook.replace(bookViews, originalViews)
      : exportedBook.replace('<x:sheets>', originalViews + '<x:sheets>');
    after.file('xl/workbook.xml', exportedBook);
  }
  const restored = [];
  for (const [id, old] of oldParts) {
    const next = newParts.get(id);
    if (!next || next.name !== old.name) throw new Error('Worksheet identity changed');
    const originalXml = await get(before, old.part);
    const exportedXml = await get(after, next.part);
    const pattern = /<x:sheetViews\b[\s\S]*?<\/x:sheetViews>/;
    const views = originalXml.match(pattern)?.[0];
    if (!views || !pattern.test(exportedXml)) throw new Error('Original worksheet view unavailable');
    after.file(next.part, exportedXml.replace(pattern, views));
    restored.push(old.name);
  }
  await fs.writeFile(staged, await after.generateAsync({type: 'nodebuffer',
    compression: 'DEFLATE', compressionOptions: {level: 6}}));
  return restored;
}

if (process.argv.includes('--commit')) {
  const receipt = await read(receiptPath);
  const verification = await read(path.join(queue, 'rank32-workbook-preservation-check.json'));
  const visual = await read(path.join(queue, 'rank32-workbook-visual-check.json'));
  if (visual.status !== 'PASS' || visual.staged_sha256 !== receipt.staged_sha256) throw new Error('Visual review has not passed for staged file');
  if (receipt.status !== 'STAGED' || verification.status !== 'PASS' ||
      digest(await fs.readFile(input)) !== receipt.prior_sha256 ||
      digest(await fs.readFile(staged)) !== receipt.staged_sha256 ||
      verification.source_sha256 !== receipt.prior_sha256 ||
      verification.staged_sha256 !== receipt.staged_sha256) {
    throw new Error('Workbook changed or preservation check failed; no overwrite');
  }
  const backup = path.join(folder, '.backups',
    `rank32-completion-${new Date().toISOString().replaceAll(':', '-')}.xlsx.bak`);
  await fs.mkdir(path.dirname(backup), {recursive: true});
  await fs.copyFile(input, backup, 1);
  await fs.rename(staged, input);
  receipt.status = 'COMMITTED';
  receipt.backup = backup;
  receipt.committed_utc = new Date().toISOString();
  receipt.current_sha256 = digest(await fs.readFile(input));
  await write(receiptPath, receipt);
  console.log(JSON.stringify(receipt));
  process.exit(0);
}

const sourceHash=digest(await fs.readFile(input));
const isRender=process.argv.includes('--render-staged');
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(isRender?staged:input));
const review=wb.worksheets.getItem('逐条对照');
const added=['v2容量对照','rank32训练记录','v2容量逐条'];
const views=[
 ['逐条对照','BA4:BB7','rank32-main-after.png'],
 [added[0],'A1:I8','rank32-summary-after.png'],
 [added[0],'A11:F20','rank32-intervals-after.png'],
 [added[0],'A30:M46','rank32-comet-bleu-after.png'],
 [added[0],'A48:M65','rank32-chrf-valid-after.png'],
 [added[1],'A1:I10','rank32-steps-after.png'],
 [added[1],'K5:P12','rank32-windows-after.png'],
 [added[1],'R5:AA41','rank32-loss-gradient-after.png'],
 [added[1],'R43:AA79','rank32-time-memory-after.png'],
 [added[1],'R81:AA98','rank32-tokens-after.png'],
 [added[2],'A1:I6','rank32-review-after.png'],
 [added[2],'J4:P9','rank32-scores-after.png']
];
async function render(items){
 for(const [sheetName,range,file] of items){
  const blob=await wb.render({sheetName,range,scale:1,format:'png'});
  await fs.writeFile(path.join(queue,file),new Uint8Array(await blob.arrayBuffer()));
 }
}
if(process.argv.includes('--inspect')){
 await render([['逐条对照','BA4:BB7','rank32-main-before.png'],['v2轮数对照','A1:I9','rank32-summary-before.png'],['v2轮数逐条','F4:J6','rank32-review-before.png']]);
 const record={source_sha256:sourceHash,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0),append_range:review.getRange('BB4:BB204').values,
 inspection:(await wb.inspect({kind:'table',range:'逐条对照!AY4:BC6',include:'values,formulas',tableMaxRows:3,tableMaxCols:5,maxChars:2500})).ndjson};
 await write(path.join(queue,'rank32-workbook-before.json'),record);
 console.log(JSON.stringify({status:'INSPECTED',source_sha256:sourceHash,sheets:record.sheets.length,charts:record.charts}));process.exit(0);
}
if(isRender){await render(views);console.log('Rendered saved staging');process.exit(0);}
if(!process.argv.includes('--stage'))throw new Error('Use --inspect, --stage, --render-staged or --commit');
const before=await read(path.join(queue,'rank32-workbook-before.json'));
if(before.source_sha256!==sourceHash||wb.worksheets.items.length!==46||wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)!==106||wb.worksheets.items.some(s=>added.includes(s.name)))throw new Error('Workbook changed or unexpected layout');
const report=path.join(root,'reports/sft-v2-rank32-20260924');
const comparison=await read(path.join(root,'reports/sft-v2-rank32-vs-rank16-20260924/summary.json'));
const summary=await read(path.join(report,'summary.json'));
const rows=await read(path.join(report,'comparison.local.json'));
const parent=await read(path.join(root,'reports/sft-v2-rank16-resumed-20260924/comparison.local.json'));
const parentSummary=await read(path.join(root,'reports/sft-v2-rank16-resumed-20260924/summary.json'));
const audit=await read(path.join(root,'reports/strong-sft-grpo-recovery-20260924/independent-compute-audit.json'));
if(audit.status!=='PASS')throw new Error('Independent audit missing');
for(const [p,h] of Object.entries(audit.sources))if(digest(await fs.readFile(path.join(root,p)))!==h)throw new Error('Source changed '+p);
const arm='expanded_depth32_lore_ui_rank32',control='expanded_depth32_lore_ui_rank16';
const result=summary.results[arm],controlResult=parentSummary.results[control];
const steps=(await read(path.join(report,'training_steps.json')))[arm];
if(rows.length!==200||steps.length!==6928||steps.reduce((s,r)=>s+r.supervised_tokens,0)!==193092)throw new Error('Population/accounting differs');
const windows=Array.from({length:Math.ceil(steps.length/100)},(_,i)=>steps.slice(i*100,(i+1)*100));
const byId=new Map(rows.map(r=>[r.segment_id,r])),parents=new Map(parent.map(r=>[r.segment_id,r]));
const previous=review.getRange('A4:BA204').values,previousFormulas=review.getRange('A4:BA204').formulas;
if(review.getRange('BB4:BB204').values.flat().some(x=>x!=null&&x!==''))throw new Error('Append column occupied');
for(const r of previous.slice(1)){const next=byId.get(r[10]);if(!next||r[1]!==next.source||r[2]!==next.reference)throw new Error('Identity mismatch');}
for(const r of rows)for(const k of ['source','reference','deepseek','deepseek_COMET'])if(r[k]!==parents.get(r.segment_id)[k])throw new Error('Control changed '+k);
const font='Helvetica Neue';
const header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:44};
const body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'};
review.getRange('BB4:BB204').copyFrom(review.getRange('AY4:AY204'),'all');
review.getRange('BB4').values=[['v2 SFT rank32 1轮（6928步）']];
review.getRange('BB5:BB204').values=previous.slice(1).map(r=>[byId.get(r[10])[arm]]);
review.getRange('BB5:BB204').format=body;review.getRange('BB:BB').format.columnWidth=38;
const table=review.tables.items.find(t=>t.name==='TranslationReview');if(!table)throw new Error('Missing main table');
const opts=Object.fromEntries(['style','showHeaders','showTotals','showBandedColumns','showFilterButton'].map(k=>[k,table[k]]));table.delete();
const widened=review.tables.add('A4:BB204',true,'TranslationReview');for(const [k,v] of Object.entries(opts))if(v!==undefined)widened[k]=v;
const sum=wb.worksheets.add(added[0]),train=wb.worksheets.add(added[1]),pairs=wb.worksheets.add(added[2]);
for(const sh of [sum,train,pairs]){sh.showGridLines=false;sh.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};}
sum.getRange('A1:M65').format={font:{name:font,size:11,color:'#293647'},rowHeight:25};sum.getRange('A:M').format.columnWidth=13;sum.getRange('A:A').format.columnWidth=25;
sum.getRange('A1').values=[['同预算的 rank16 与 rank32 对照']];sum.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};
sum.getRange('A2').values=[['同一6928条、全32层、学习率5e-6、一轮；训练容量仅改变rank，各按预定最低验证loss选点。']];
sum.getRange('A3').values=[['200条开发验证、21组；DeepSeek是原固定单轮缓存。最终test/challenge未使用。']];
sum.getRange('A5:I5').values=[['系统','COMET','BLEU','chrF','验证loss','选中步数','训练条目','监督token','可训练参数']];sum.getRange('A5:I5').format=header;
sum.getRange('A6:I8').values=['control','candidate','deepseek'].map((a,i)=>[i===0?'SFT rank16':i===1?'SFT rank32':'DeepSeek 原单轮',comparison.aggregate_metrics.COMET[a],comparison.aggregate_metrics.BLEU[a],comparison.aggregate_metrics.chrF[a],i<2?[controlResult,result][i].selected_valid_loss:null,i<2?6928:null,i<2?6928:null,i<2?193092:null,i<2?[controlResult,result][i].trainable_parameters:null]);
sum.getRange('B6:B8').formulas=['J','K','L'].map(c=>["=AVERAGE('v2容量逐条'!"+c+'5:'+c+'204)']);
sum.getRange('B6:B8').setNumberFormat('0.00000');sum.getRange('C6:D8').setNumberFormat('0.000');sum.getRange('E6:E8').setNumberFormat('0.00000');sum.getRange('F6:I8').setNumberFormat('#,##0');
sum.getRange('A11:F11').values=[['配对差值','指标','均值差','95%下界','95%上界','重采样次数']];sum.getRange('A11:F11').format=header;
const contrasts=[['candidate_minus_control','rank32 − rank16',7,6],['candidate_minus_deepseek','rank32 − DeepSeek',7,8]];
const intervals=[];for(const [k,label] of contrasts)for(const metric of ['COMET','BLEU','chrF']){const c=comparison.contrasts[k][metric];intervals.push([label,metric,c.delta,...c.paired_group_bootstrap_95_percent,2000]);}
sum.getRange('A12:F17').values=intervals;contrasts.forEach(([k,l,c,r],i)=>['B','C','D'].forEach((col,j)=>sum.getRange('C'+(12+i*3+j)).formulas=[['='+col+c+'-'+col+r]]));sum.getRange('C12:E17').setNumberFormat('0.00000');
sum.getRange('A19').values=[['rank32未同时改善COMET与BLEU，当前保留rank16；三个指标的配对差值区间均跨0。']];
sum.getRange('A20').values=[['单训练种子、重复开发探索，区间未作多重校正；不能据此断言增加rank一定无效。']];
sum.getRange('A22:D22').values=[['训练步数','rank16验证loss','rank32验证loss','差值32−16']];sum.getRange('A22:D22').format=header;
sum.getRange('A23:C29').values=result.checkpoints.map((r,i)=>[String(r.step),controlResult.checkpoints[i].loss,r.loss]);sum.getRange('D23:D29').formulas=result.checkpoints.map((r,i)=>['=C'+(i+23)+'-B'+(i+23)]);sum.getRange('B23:D29').setNumberFormat('0.00000');
sum.getRange('F22:I22').values=[['系统','COMET差','BLEU差','chrF差']];sum.getRange('F22:I22').format=header;
sum.getRange('F23:I25').formulas=[6,7,8].map(r=>['=A'+r,'=B'+r+'-B$8','=C'+r+'-C$8','=D'+r+'-D$8']);sum.getRange('G23:I25').setNumberFormat('0.00000');
function chart(sh,kind,ranges,title,start,end,format){
 const src=ranges.map(r=>sh.getRange(r));const c=sh.charts.add(kind,src.length===1?src[0]:src);
 c.title=title;c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.hasLegend=c.series.items.length>1;
 c.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};
 c.xAxis={axisType:'textAxis',tickLabelPosition:'low',textStyle:{typeface:font,fontSize:10}};
 c.yAxis={numberFormatCode:format,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};
 if(kind==='bar')c.yAxis={crossBetween:'between',crosses:'autoZero'};
 c.series.items.forEach((s,i)=>{s.fill=['#2D5278','#CA8A2D'][i%2];});c.setPosition(start,end);return c;
}
chart(sum,'bar',['F22:G25'],'COMET相对DeepSeek差值（零为持平）','A30','G46','0.000');
chart(sum,'bar',['F22:F25','H22:H25'],'BLEU相对DeepSeek差值（零为持平）','G30','M46','0.0');
chart(sum,'bar',['F22:F25','I22:I25'],'chrF相对DeepSeek差值（零为持平）','A48','G64','0.00');
chart(sum,'line',['A22:C29'],'七个验证节点','G48','M64','0.00');
sum.getRange('A65').values=[['来源：sft-v2-rank32-vs-rank16-20260924/summary.json；两组原始评分及完整训练记录。']];
train.getRange('A1').values=[['rank32完整训练记录']];train.getRange('A2').values=[['6928次参数更新，193092监督token；原始记录逐步保留，右侧为100步加权曲线。']];train.getRange('A3').values=[['最后窗口28步。进程Metal峰值、更新耗时不能直接视为总内存或独立能耗对照。']];
train.getRange('A5:I5').values=[['步数','条目ID','训练loss','裁剪前梯度范数','更新秒数','序列token','监督token','Metal峰值GB','Metal活动GB']];train.getRange('A5:I5').format=header;
train.getRange('A6:I6933').values=steps.map(s=>[s.step,s.segment_id,s.loss,s.gradient_norm_before_clip,s.seconds,s.complete_tokens,s.supervised_tokens,s.peak_metal_gb,s.active_metal_gb]);train.getRange('A6:I6933').format={font:{name:font,size:11,color:'#293647'},rowHeight:23};
train.getRange('A:I').format.columnWidth=14;train.getRange('B:B').format.columnWidth=29;train.getRange('C6:E6933').setNumberFormat('0.00000');train.getRange('H6:I6933').setNumberFormat('0.000');train.tables.add('A5:I6933',true,'V2Rank32TrainingSteps');train.freezePanes.freezeRows(5);
train.getRange('K5:P5').values=[['窗口末步','窗口加权loss','平均梯度范数','平均更新秒数','峰值GB','累计监督token']];train.getRange('K5:P5').format=header;train.getRange('K:P').format.columnWidth=18;
train.getRange('K6:K75').values=windows.map(w=>[w.at(-1).step]);
train.getRange('L6:P75').formulas=windows.map(w=>{const lo=w[0].step+5,hi=w.at(-1).step+5;return ['=SUMPRODUCT(C'+lo+':C'+hi+',G'+lo+':G'+hi+')/SUM(G'+lo+':G'+hi+')','=AVERAGE(D'+lo+':D'+hi+')','=AVERAGE(E'+lo+':E'+hi+')','=MAX(H'+lo+':H'+hi+')','=SUM(G$6:G'+hi+')'];});
train.getRange('L6:O75').setNumberFormat('0.00000');train.getRange('P6:P75').setNumberFormat('#,##0');
for(const [c,t,s,e,f] of [['L','训练loss：100步参考token加权','R5','AA22','0.00'],['M','平均裁剪前梯度范数','R24','AA41','0.0'],['N','平均更新秒数','R43','AA60','0.00'],['O','进程Metal峰值GB','R62','AA79','0.0'],['P','累计监督token','R81','AA98','#,##0']])chart(train,'line',['K5:K75',c+'5:'+c+'75'],t,s,e,f);
pairs.getRange('A1').values=[['同条目的 rank16、rank32 与 DeepSeek 译文']];pairs.getRange('A2').values=[['H列填写偏好，I列自由评价。所有旧人工评价均保留，分数仅作辅助。']];
pairs.getRange('A4:P4').values=[['序号','本地化键','英文原文','项目参考译文','SFT rank16','SFT rank32','DeepSeek 原单轮','偏好系统','我的评价','rank16\nCOMET','rank32\nCOMET','DeepSeek\nCOMET','32减16','32减DeepSeek','条目ID','分组ID']];pairs.getRange('A4:P4').format=header;
pairs.getRange('A5:P204').values=rows.map((r,i)=>[i+1,r.key,r.source,r.reference,parents.get(r.segment_id)[control],r[arm],r.deepseek,null,null,parents.get(r.segment_id)[control+'_COMET'],r[arm+'_COMET'],r.deepseek_COMET,null,null,r.segment_id,r.group_id]);
pairs.getRange('M5:N204').formulas=rows.map((r,i)=>['=K'+(i+5)+'-J'+(i+5),'=K'+(i+5)+'-L'+(i+5)]);pairs.getRange('A5:P204').format={...body,rowHeight:120};
pairs.getRange('A:A').format.columnWidth=7;pairs.getRange('B:B').format.columnWidth=28;pairs.getRange('C:G').format.columnWidth=38;pairs.getRange('H:H').format.columnWidth=16;pairs.getRange('I:I').format.columnWidth=38;pairs.getRange('J:N').format.columnWidth=18;pairs.getRange('O:P').format.columnWidth=30;pairs.getRange('H5:I204').format.fill='#FFF2CC';pairs.getRange('H5:H204').dataValidation={rule:{type:'list',values:['rank16','rank32','DeepSeek','并列','均需修改']}};pairs.getRange('J5:N204').setNumberFormat('0.00000');
rows.forEach((r,i)=>{const vals=[r.source,r.reference,parents.get(r.segment_id)[control],r[arm],r.deepseek];const lines=Math.max(...vals.map(v=>v.split('\n').reduce((n,l)=>n+Math.max(1,Math.ceil([...l].reduce((w,c)=>w+(c.codePointAt(0)>255?14:7),0)/266)),0)));pairs.getRange('A'+(i+5)+':P'+(i+5)).format.rowHeight=Math.min(405,Math.max(120,lines*16+24));});
pairs.tables.add('A4:P204',true,'V2CapacityTranslationReview');pairs.freezePanes.freezeRows(4);
if(JSON.stringify(review.getRange('A4:BA204').values)!==JSON.stringify(previous)||JSON.stringify(review.getRange('A4:BA204').formulas)!==JSON.stringify(previousFormulas))throw new Error('Old review data changed');
const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20},summary:'rank32 appended formula scan'});await fs.writeFile(path.join(queue,'rank32-workbook-formula-scan.ndjson'),scan.ndjson);
await render(views);console.log(JSON.stringify({stage:'export_started',heap_gb:process.memoryUsage().heapUsed/1e9}));
await (await SpreadsheetFile.exportXlsx(wb)).save(staged);if(digest(await fs.readFile(input))!==sourceHash)throw new Error('Original workbook changed during staging');
const restored=await preserveOriginalViews();
const receipt={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceHash,staged_sha256:digest(await fs.readFile(staged)),report_manifest_sha256:digest(await fs.readFile(path.join(report,'analysis-manifest.json'))),new_sheets:added,appended_columns:'BB',candidate_rows:200,manual_review_rows:200,new_manual_columns:['H','I'],preserved_manual_columns:['逐条对照!J','共享资料逐条!L:M','v2秩逐条!G:H','v2轮数逐条!H:I'],preserved_original_views:restored,chart_count:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)};
await write(receiptPath,receipt);console.log(JSON.stringify(receipt));
