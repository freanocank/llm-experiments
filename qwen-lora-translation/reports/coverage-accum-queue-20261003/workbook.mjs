import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';
import JSZip from 'jszip';

const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.coverage-accum-staging.xlsx');
const report=path.join(root,'reports/coverage-accum-20261003');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const names=['有效批次结果','有效批次训练','有效批次开发逐条','有效批次回归逐条','有效批次数据'];
const receipt=path.join(dir,'workbook-update-receipt.json');

async function preserveViews(){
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
    if(!p.test(o)||!p.test(t))throw Error('Missing original view');next.file(n.part,t.replace(p,o.match(p)[0]));}
  await fs.writeFile(staged,await next.generateAsync({type:'nodebuffer',compression:'DEFLATE',compressionOptions:{level:6}}));
}
if(process.argv.includes('--commit')){
  const r=await read(receipt),v=await read(path.join(dir,'workbook-preservation-check.json')),i=await read(path.join(dir,'workbook-visual-check.json'));
  if(r.status!=='STAGED'||v.status!=='PASS'||i.status!=='PASS'||v.staged_sha256!==r.staged_sha256||i.staged_sha256!==r.staged_sha256||v.source_sha256!==r.prior_sha256||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Files changed or checks incomplete');
  const backup=path.join(parent,'.backups','coverage-accum-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
  await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
if(process.argv.includes('--verify-saved')){
  const r=await read(receipt),b=await fs.readFile(staged);if(digest(b)!==r.staged_sha256)throw Error('Staged hash changed');
  const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
  for(const[range,name]of [['X11:AH27','dpo-loss'],['X30:AH46','nll-loss'],['X49:AH65','valid-loss'],['X68:AH84','gradient'],['X87:AH103','memory'],['X106:AH122','margin']]){
    const blob=await saved.render({sheetName:names[1],range,scale:1,format:'png'});await fs.writeFile(path.join(dir,`saved-${name}.png`),new Uint8Array(await blob.arrayBuffer()));
  }
  await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:6,utc:new Date().toISOString()});
  console.log('SAVED_WORKBOOK_REIMPORTED_AND_CHARTS_RENDERED');process.exit(0);
}

const sourceSHA=digest(await fs.readFile(input));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
async function render(sheet,range,file){const b=await wb.render({sheetName:sheet,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--inspect')){
 await render('覆盖偏好结果','A1:H10','before-summary.png');await render('覆盖偏好回归逐条','L4:R6','before-review.png');
 await write(path.join(dir,'workbook-before.json'),{source_sha256:sourceSHA,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)});console.log('INSPECTED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --inspect, --stage, --verify-saved or --commit');
const before=await read(path.join(dir,'workbook-before.json'));
if(before.source_sha256!==sourceSHA||names.some(n=>wb.worksheets.items.some(s=>s.name===n)))throw Error('Source changed or sheets already exist');
const audit=await read(path.join(report,'independent-audit.json'));
if(audit.status!=='PASS'||digest(await fs.readFile(audit.summary.path))!==audit.summary.sha256)throw Error('Scientific audit changed');
const summary=await read(path.join(report,'summary.json')),config=await read(path.join(root,'configs/coverage_accum_20261003.json'));
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:40};
const sheets=names.map(n=>wb.worksheets.add(n));for(const s of sheets)s.showGridLines=false;
function title(s,t,sub){s.getRange('A1').values=[[t]];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};s.getRange('A2').values=[[sub]];s.getRange('A2').format={font:{name:font,size:11},rowHeight:32};}
function literal(t){return typeof t==='string'&&t.startsWith('=')?"'"+t:t;}
function rowHeight(s,row,texts,last){const lines=Math.max(...texts.map(t=>String(t??'').split('\n').reduce((n,x)=>n+Math.max(1,Math.ceil([...x].reduce((a,c)=>a+(c.codePointAt(0)>255?14:7),0)/320)),0)));s.getRange(`A${row}:${last}${row}`).format.rowHeight=Math.min(405,Math.max(140,lines*16+24));}
const systems=['G_parent','batch1_sft','batch1_dpo','sft','dpo'];
const labels=['冻结GRPO起点','batch1 SFT','batch1 DPO','batch2 SFT','batch2 DPO'];
const ss=sheets[0];ss.getRange('A1:H72').format={...body,rowHeight:30};ss.getRange('A:A').format.columnWidth=28;ss.getRange('B:D').format.columnWidth=17;ss.getRange('E:H').format.columnWidth=19;
title(ss,'有效批次2：SFT与DPO','同父模型、同44对、两遍88次样本曝光；有效批次2每组44次更新。');ss.getRange('A1:H1').merge();ss.getRange('A2:H2').merge();
for(const[split,start]of [['dev200',4],['regression300',18]]){
 const d=summary.splits[split];ss.getRange(`A${start}:H${start}`).values=[[split==='dev200'?'开发集200条':'已暴露回归300条','COMET','BLEU','chrF','长度截止','空输出','结构待审条数','大规模变量重复']];ss.getRange(`A${start}:H${start}`).format=header;
 ss.getRange(`A${start+1}:H${start+5}`).values=systems.map((k,i)=>[labels[i],...['COMET','BLEU','chrF'].map(m=>d.metrics[m][k]),...['caps','empty','syntax_review_candidates','large_dynamic_repetition'].map(m=>d.diagnostics[k][m])]);
 ss.getRange(`A${start+6}:H${start+6}`).values=[['DeepSeek十轮均值',...['COMET','BLEU','chrF'].map(m=>d.comparisons[m].DeepSeek10_mean),null,null,null,null]];
 ss.getRange(`B${start+1}:B${start+6}`).setNumberFormat('0.00000');ss.getRange(`C${start+1}:D${start+6}`).setNumberFormat('0.000');
}
for(const[r,t]of [[30,'开发筛选：'+(summary.dev_selection.provisional_candidate?summary.dev_selection.provisional_candidate+'通过既定点值门槛':'没有端点通过全部门槛')],[31,'两组终点预先固定44步，22步仅诊断；开发门槛在新回归生成前冻结。'],[32,'空白COMET表示整组无法完整评分；保留全文，禁止截断或删除无法评分的条目。']]){ss.getRange(`A${r}:H${r}`).merge();ss.getRange('A'+r).values=[[t]];ss.getRange(`A${r}:H${r}`).format.rowHeight=42;}
ss.getRange('A34:F34').values=[['人群','比较项','指标','差值','95%下限','95%上限']];ss.getRange('A34:F34').format=header;
const contrastLabels=[['dpo_minus_sft','batch2 DPO−batch2 SFT'],['dpo_minus_batch1_dpo','batch2 DPO−batch1 DPO'],['sft_minus_batch1_sft','batch2 SFT−batch1 SFT'],['dpo_minus_DeepSeek10','batch2 DPO−DeepSeek'],['sft_minus_DeepSeek10','batch2 SFT−DeepSeek']];
ss.getRange('A35:F54').values=['dev200','regression300'].flatMap(split=>contrastLabels.flatMap(([key,label])=>['COMET','BLEU'].map(metric=>{const v=summary.splits[split].comparisons[metric].pairs[key];return[split==='dev200'?'开发集':'暴露回归',label,metric,v.delta,...(v.ci95??[null,null])];})));ss.getRange('D35:F54').setNumberFormat('0.00000');ss.getRange('A35:F54').format.rowHeight=40;
const notes=[
'分组配对重采样2000次；DeepSeek比较同时重采样轮次。开发和回归已曝光，不是新独立确认。',
'每组44对两遍、88次样本曝光、44次更新；累积两条原始梯度后只裁剪一次。6888原译token，DPO另6678负例token。',
'与冻结batch1比更新数88变44、样本曝光相同；不能把结果单独归因于裁剪机制。',
'旧27对＋新增17对，其中长文本9条、多实体线索4条；限制重复模板，原译和历史负例均未改写。',
'助手依据原文筛选，尚无独立人工金标；原译可能有错。训练拟合及自动分数不是人工语义准确率。',
'继承batch1的来源修正：原首版长序列核对失败、0正式更新；本轮沿用同一微分图参考logp，短／长平均梯度核对通过。',
'逐条页L列选偏好、M列写评价；数据页J/K列复核训练对。全部新人工输入格留空，原表内容保持。',
'方法：https://arxiv.org/abs/2305.18290；本地MLX标准DPO，回答logp求和，不加SFT保持项。',
'GPU短／长496项平均梯度核对、可逆更新与重载通过后，才正式训练。本页是有效批次2的实际结果。',
'来源：coverage-accum-20261003/summary.json、全量原文译文、训练日志和独立审计。',
'没有新增API、下载或challenge评测；没有因回归结果重选终点。',
'累计Metal峰值SFT39.850／DPO47.196GB包含独立两损失长序列探针；不是顺序训练的瞬时占用。',
'更新计时SFT185.40／DPO375.13秒含目标诊断，排除启动、探针及原生验证；新实现合并辅助前向，不能单独归因于batch。'];
notes.forEach((t,i)=>{const r=i+57;ss.getRange(`A${r}:H${r}`).merge();ss.getRange('A'+r).values=[[t]];ss.getRange(`A${r}:H${r}`).format.rowHeight=40;});
const tr=sheets[1];title(tr,'有效批次2训练轨迹','原译NLL与DPO目标分开展示；同样本顺序、相同200条验证，固定44步终点。训练损失为两条各自损失的平均。');tr.getRange('A1:W1').merge();tr.getRange('A2:W2').merge();tr.getRange('A:W').format.columnWidth=17;
tr.getRange('A4:O4').values=[['更新步','原译token','SFT两条平均CE','DPO原始损失','SFT梯度','DPO梯度','SFT秒','DPO秒','SFT峰值GB','DPO峰值GB','SFT NLL9步加权','DPO NLL9步加权','DPO损失9步均值','SFT margin','DPO margin']];tr.getRange('A4:O4').format=header;
const logs={},valid={};for(const a of ['sft','dpo']){const run=path.join(root,config.arms[a].run);logs[a]=(await fs.readFile(path.join(run,'logs/train_steps.jsonl'),'utf8')).trim().split('\n').map(JSON.parse);if(logs[a].length!==44)throw Error('Missing steps');valid[a]=await Promise.all([0,22,44].map(async n=>(await read(path.join(run,`outputs/valid_step_${String(n).padStart(4,'0')}.json`))).loss));}
tr.getRange('A5:J48').values=logs.sft.map((a,i)=>{const b=logs.dpo[i];if(a.step!==b.step||JSON.stringify(a.segment_ids)!==JSON.stringify(b.segment_ids))throw Error('Order mismatch');return[a.step,a.chosen_tokens,a.loss,b.loss,a.gradient_norm_before_clip,b.gradient_norm_before_clip,a.seconds,b.seconds,a.peak_metal_gb,b.peak_metal_gb];});tr.getRange('A5:W48').format={...body,rowHeight:24};tr.getRange('C5:W48').setNumberFormat('0.0000');
tr.getRange('N5:O48').values=logs.sft.map((r,i)=>[r.preference_margin,logs.dpo[i].preference_margin]);
tr.getRange('S4:T4').values=[['SFT原译NLL','DPO原译NLL']];tr.getRange('S4:T4').format=header;tr.getRange('V4:W4').values=[['SFT原译logp','DPO原译logp']];tr.getRange('V4:W4').format=header;tr.getRange('V5:W48').values=logs.sft.map((r,i)=>[r.chosen_logp,logs.dpo[i].chosen_logp]);
for(let i=0;i<44;i++){const r=i+5,s=Math.max(5,r-8);tr.getRange(`S${r}:T${r}`).formulas=[[`=-V${r}/B${r}`,`=-W${r}/B${r}`]];tr.getRange(`K${r}:M${r}`).formulas=[[`=SUMPRODUCT(S${s}:S${r},B${s}:B${r})/SUM(B${s}:B${r})`,`=SUMPRODUCT(T${s}:T${r},B${s}:B${r})/SUM(B${s}:B${r})`,`=AVERAGE(D${s}:D${r})`]];}
tr.getRange('P4:R4').values=[['验证节点','SFT验证loss','DPO验证loss']];tr.getRange('P4:R4').format=header;tr.getRange('P5:R7').values=[0,22,44].map((n,i)=>[n+'步',valid.sft[i],valid.dpo[i]]);tr.getRange('Q5:R7').setNumberFormat('0.00000');tr.freezePanes.freezeRows(4);
for(const[cols,label,start,end,fmt]of [[['A4:A48','M4:M48'],'DPO损失：9步均值','X11','AH27','0.000'],[['A4:A48','K4:K48','L4:L48'],'原译NLL：9步token加权均值','X30','AH46','0.000'],[['P4:P7','Q4:Q7','R4:R7'],'全200条原生验证loss','X49','AH65','0.000'],[['A4:A48','E4:E48','F4:F48'],'各自目标裁剪前梯度范数','X68','AH84','0.0'],[['A4:A48','I4:I48','J4:J48'],'累计Metal内存峰值 GB','X87','AH103','0.0'],[['A4:A48','N4:N48','O4:O48'],'更新前两对平均偏好margin','X106','AH122','0.00']]){
 const chart=tr.charts.add('line',cols.map(x=>tr.getRange(x)));chart.title=label;chart.titleTextStyle.typeface=font;chart.titleTextStyle.fontSize=13;chart.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};chart.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};chart.yAxis={numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};chart.series.items.forEach((s,i)=>s.fill=i===1?'#B4872A':'#2D5278');chart.setPosition(start,end);
}
for(const[si,split,n,table]of [[2,'dev200',200,'AccumDevReview'],[3,'regression300',300,'AccumRegReview']]){
 const sh=sheets[si],rows=await read(path.join(report,split+'.comparison.json'));if(rows.length!==n)throw Error('Population');title(sh,split==='dev200'?'有效批次开发集逐条':'有效批次暴露回归逐条','L列选偏好，M列写评价；完整原文与译文，结构提示需结合实际使用判断。');sh.getRange('A1:R1').merge();sh.getRange('A2:R2').merge();
 sh.getRange('A4:R4').values=[['序号','英文原文','项目参考','batch1 SFT','batch1 DPO','batch2 SFT','batch2 DPO','DeepSeek第1轮','batch2 SFT COMET','batch2 DPO COMET','DPO减SFT','偏好','我的评价','DeepSeek COMET','条目ID','分组ID','文本模块','结构待审系统']];sh.getRange('A4:R4').format=header;
 const order=['batch1_sft','batch1_dpo','sft','dpo','DS_01'];const matrix=rows.map((r,i)=>[i+1,r.source,r.reference,...order.map(k=>r.translations[k]),r.COMET.sft,r.COMET.dpo,null,null,null,r.COMET.DS_01,r.segment_id,r.group_id,r.module,Object.entries(r.checks).filter(([k,f])=>order.includes(k)&&f.syntax_review_flags.length).map(([k])=>k).join(', ')]);
 sh.getRange(`A5:R${n+4}`).values=matrix.map(r=>r.map(literal));sh.getRange(`K5:K${n+4}`).formulas=rows.map((r,i)=>[r.COMET.sft==null||r.COMET.dpo==null?'':`=J${i+5}-I${i+5}`]);sh.getRange(`A5:R${n+4}`).format={...body,rowHeight:140};sh.getRange('A:A').format.columnWidth=7;sh.getRange('B:H').format.columnWidth=44;sh.getRange('I:K').format.columnWidth=18;sh.getRange('L:L').format.columnWidth=23;sh.getRange('M:M').format.columnWidth=44;sh.getRange('N:N').format.columnWidth=19;sh.getRange('O:R').format.columnWidth=29;sh.getRange(`I5:K${n+4}`).setNumberFormat('0.00000');sh.getRange(`N5:N${n+4}`).setNumberFormat('0.00000');sh.getRange(`L5:M${n+4}`).format.fill='#FFF2CC';
 sh.getRange(`L5:L${n+4}`).dataValidation={rule:{type:'list',values:['batch1 SFT','batch1 DPO','batch2 SFT','batch2 DPO','DeepSeek','并列','均需修改']}};sh.tables.add(`A4:R${n+4}`,true,table);sh.freezePanes.freezeRows(4);if(split==='regression300')sh.getRange('D:D').format.columnWidth=68;matrix.forEach((r,i)=>rowHeight(sh,i+5,r.slice(1,8),'R'));
}
const ds=sheets[4],pairs=await read(path.join(root,config.arms.sft.package,'preference-pairs.json'));
title(ds,'44对偏好训练数据','项目原译与已有错误候选；助手原文核对仍可错，J/K列留给人工复核。');ds.getRange('A1:K1').merge();ds.getRange('A2:K2').merge();ds.getRange('A4:K4').values=[['序号','英文原文','原译正例','已有模型负例','条目ID','错误类别','筛选理由','来源批次','原文空格词数','我的判断','我的评价']];ds.getRange('A4:K4').format=header;
const dm=pairs.map((r,i)=>[i+1,r.source,r.project_target,r.rejected_candidate,r.segment_id,r.error_category,r.review_reason,r.coverage_origin==='legacy27'?'旧27对':'新增17对',r.source.trim().split(/\s+/).length,null,null]);ds.getRange('A5:K48').values=dm.map(r=>r.map(literal));ds.getRange('A5:K48').format={...body,rowHeight:140};ds.getRange('A:A').format.columnWidth=7;ds.getRange('B:D').format.columnWidth=50;ds.getRange('E:F').format.columnWidth=29;ds.getRange('G:G').format.columnWidth=44;ds.getRange('H:J').format.columnWidth=21;ds.getRange('K:K').format.columnWidth=44;ds.getRange('J5:K48').format.fill='#FFF2CC';ds.getRange('J5:J48').dataValidation={rule:{type:'list',values:['原译更好','候选更好','差异不明确','原译有问题','需游戏上下文']}};ds.tables.add('A4:K48',true,'AccumTrainingPairs');ds.freezePanes.freezeRows(4);dm.forEach((r,i)=>rowHeight(ds,i+5,r.slice(1,4).concat(r[6]),'K'));
await fs.writeFile(path.join(dir,'workbook-inspection.ndjson'),(await wb.inspect({kind:'table',range:names[0]+'!A4:H14',include:'values,formulas',tableMaxRows:11,tableMaxCols:8,maxChars:6500})).ndjson);
await fs.writeFile(path.join(dir,'workbook-formula-scan.ndjson'),(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}})).ndjson);
for(const[sh,range,file]of [[names[0],'A1:H10','dev-results.png'],[names[0],'A18:H28','reg-results.png'],[names[0],'A34:F54','intervals.png'],[names[0],'A57:H67','caveats.png'],[names[1],'A1:O8','training-table.png'],[names[1],'X11:AH27','dpo-loss.png'],[names[1],'X30:AH46','nll-loss.png'],[names[1],'X49:AH65','valid-loss.png'],[names[1],'X68:AH84','gradient.png'],[names[1],'X87:AH103','memory.png'],[names[1],'X106:AH122','margin.png'],[names[2],'B4:H6','dev.png'],[names[3],'F4:H6','regression.png'],[names[3],'L4:R6','notes.png'],[names[4],'B4:D6','pairs.png'],[names[4],'F4:K6','pair-review.png']])await render(sh,range,file);
await(await SpreadsheetFile.exportXlsx(wb)).save(staged);if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User edited workbook during staging');await preserveViews();
const r={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,sheets:before.sheets.length+5,charts:before.charts+6,appended_new_model_translations:1000,new_manual_cells:1088,old_sheets_untouched:true};await write(receipt,r);console.log(JSON.stringify(r));
