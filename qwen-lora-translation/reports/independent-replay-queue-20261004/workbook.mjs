import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile, Workbook} from '@oai/artifact-tool';
import JSZip from 'jszip';

const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.independent-replay-staging.xlsx');
const report=path.join(root,'reports/independent-replay-20261004');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const names=['独立回放结果','独立回放训练','独立回放开发逐条','独立回放回归逐条','独立回放数据'];
const receipt=path.join(dir,'workbook-update-receipt.json');
if(process.argv.includes('--help-export')){
  const helpBook=Workbook.create();console.log(JSON.stringify(helpBook.help('SpreadsheetFile.exportXlsx',{include:'index,notes,examples',maxChars:3000})));process.exit(0);
}
if(process.argv.includes('--help-axis')){
  const helpBook=Workbook.create();console.log(JSON.stringify(helpBook.help('chart.axis',{include:'index,notes,examples',maxChars:4000})));process.exit(0);
}
async function exportBounded(book,target){
 const inspectMethod=book.inspect,originalInspect=book.inspect.bind(book);
 book.inspect=async request=>{
  if(!(request.maxChars===0&&String(request.kind).includes('computedStyle')&&String(request.kind).includes('workbook')))return originalInspect(request);
  const overview=await originalInspect({kind:'workbook,sheet,table,definedName,drawing',maxChars:50000,tableMaxRows:2,tableMaxCols:6,tableMaxCellChars:120});
  const chunks=[overview.ndjson],scopes=[];
  for(const name of names){
   const query={kind:'region,formula,computedStyle,thread,conditionalFormatting',sheetId:name,range:'A1:X52',maxChars:8000,tableMaxRows:8,tableMaxCols:8,tableMaxCellChars:160,options:{maxResults:100}};
   const result=await originalInspect(query);chunks.push(result.ndjson);scopes.push({sheet:name,range:query.range,truncated:result.truncated});
  }
  await write(path.join(dir,'export-inspection-scope.json'),{status:'BOUNDED_EXPORT_DIAGNOSTICS_FULL_XML_CHECK_REQUIRED',overview_truncated:overview.truncated,new_sheet_scopes:scopes,unbounded_legacy_style_dump:false,old_workbook_cells_modified:false});
  return {...overview,ndjson:chunks.join('\n'),truncated:true};
 };
 try{await(await SpreadsheetFile.exportXlsx(book)).save(target);}finally{book.inspect=inspectMethod;}
}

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
  const backup=path.join(parent,'.backups','independent-replay-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
  await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
if(process.argv.includes('--verify-saved')){
  const r=await read(receipt),b=await fs.readFile(staged);if(digest(b)!==r.staged_sha256)throw Error('Staged hash changed');
  const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
  for(const[range,name]of [['X11:AH27','dpo-loss'],['X30:AH46','replay-loss'],['X49:AH65','valid-loss'],['X68:AH84','gradient'],['X87:AH103','memory'],['X106:AH122','components']]){
    const blob=await saved.render({sheetName:names[1],range,scale:1,format:'png'});await fs.writeFile(path.join(dir,`saved-${name}.png`),new Uint8Array(await blob.arrayBuffer()));
  }
  await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:6,utc:new Date().toISOString()});
  console.log('SAVED_WORKBOOK_REIMPORTED_AND_CHARTS_RENDERED');process.exit(0);
}
if(process.argv.includes('--fix-memory-saved')){
 const r=await read(receipt);if(r.status!=='STAGED'||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Staged/source drift');
 const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(staged)),tr=saved.worksheets.items.find(s=>s.name===names[1]);
 tr.getRange('X4').values=[['零基线（GB，非模型）']];tr.getRange('X4').format={fill:'#2D5278',font:{name:'Helvetica Neue',size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center'};
 tr.getRange('X:X').format.columnWidth=17;tr.getRange('X5:X48').values=Array.from({length:44},()=>[0]);tr.getRange('X5:X48').setNumberFormat('0.0');
 const chart=tr.charts.items.find(c=>c.title.text==='累计Metal峰值 GB');if(!chart)throw Error('Memory chart missing');
 chart.setData(['A4:A48','J4:J48','K4:K48','X4:X48'].map(a=>tr.getRange(a)));chart.series.items.forEach((s,i)=>s.fill=['#2D5278','#B4872A','#B7B7B7'][i]);
 await exportBounded(saved,staged);await preserveViews();r.staged_sha256=digest(await fs.readFile(staged));r.memory_zero_reference='Explicit zero helper, not a third model observation';r.visual_fix_utc=new Date().toISOString();await write(receipt,r);
 console.log('STAGED_MEMORY_ZERO_REFERENCE_ADDED');process.exit(0);
}

const sourceSHA=digest(await fs.readFile(input));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
async function render(sheet,range,file){const b=await wb.render({sheetName:sheet,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--inspect')){
 await render('有效批次结果','A1:H10','before-summary.png');await render('有效批次回归逐条','L4:R6','before-review.png');
 await write(path.join(dir,'workbook-before.json'),{source_sha256:sourceSHA,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)});console.log('INSPECTED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --inspect, --stage, --verify-saved or --commit');
const before=await read(path.join(dir,'workbook-before.json'));
if(before.source_sha256!==sourceSHA||names.some(n=>wb.worksheets.items.some(s=>s.name===n)))throw Error('Source changed or sheets already exist');
const audit=await read(path.join(report,'independent-audit.json'));
if(audit.status!=='PASS'||digest(await fs.readFile(audit.summary.path))!==audit.summary.sha256)throw Error('Scientific audit changed');
if((await read(path.join(dir,'control-reproduction-audit.json'))).status!=='PASS')throw Error('Control not reproduced');
const summary=await read(path.join(report,'summary.json')),config=await read(path.join(root,'configs/independent_replay_20261004.json'));
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:40};
const sheets=names.map(n=>wb.worksheets.add(n));for(const s of sheets)s.showGridLines=false;
function title(s,t,sub){s.getRange('A1').values=[[t]];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};s.getRange('A2').values=[[sub]];s.getRange('A2').format={font:{name:font,size:11},rowHeight:40};}
function literal(t){return typeof t==='string'&&t.startsWith('=')?"'"+t:t;}
function rowHeight(s,row,texts,last){const lines=Math.max(...texts.map(t=>String(t??'').split('\n').reduce((n,x)=>n+Math.max(1,Math.ceil([...x].reduce((a,c)=>a+(c.codePointAt(0)>255?14:7),0)/320)),0)));s.getRange(`A${row}:${last}${row}`).format.rowHeight=Math.min(405,Math.max(140,lines*16+24));}
const systems=['G_parent','batch1_dpo','batch2_sft','batch2_dpo','mixed'];
const labels=['冻结GRPO起点','原batch1 DPO','原batch2 SFT','纯DPO精确复算','DPO＋独立回放'];
const ss=sheets[0];ss.getRange('A1:H70').format={...body,rowHeight:30};ss.getRange('A:A').format.columnWidth=28;ss.getRange('B:D').format.columnWidth=17;ss.getRange('E:H').format.columnWidth=19;
title(ss,'DPO与独立原译回放','固定44对偏好和44次更新；混合条件额外44条真实原译、1661监督token。');ss.getRange('A1:H1').merge();ss.getRange('A2:H2').merge();
for(const[split,start]of [['dev200',4],['regression300',18]]){
 const d=summary.splits[split];ss.getRange(`A${start}:H${start}`).values=[[split==='dev200'?'开发集200条':'已暴露回归300条','COMET','BLEU','chrF','长度截止','空输出','结构待审条数','大规模变量重复']];ss.getRange(`A${start}:H${start}`).format=header;
 ss.getRange(`A${start+1}:H${start+5}`).values=systems.map((k,i)=>[labels[i],...['COMET','BLEU','chrF'].map(m=>d.metrics[m][k]),...['caps','empty','syntax_review_candidates','large_dynamic_repetition'].map(m=>d.diagnostics[k][m])]);
 ss.getRange(`A${start+6}:H${start+6}`).values=[['DeepSeek十轮均值',...['COMET','BLEU','chrF'].map(m=>d.comparisons[m].DeepSeek10_mean),null,null,null,null]];
 ss.getRange(`B${start+1}:B${start+6}`).setNumberFormat('0.00000');ss.getRange(`C${start+1}:D${start+6}`).setNumberFormat('0.000');
}
for(const[r,t]of [[30,'开发筛选：'+(summary.dev_selection.provisional_candidate?'混合条件通过既定点值门槛':'混合条件未通过全部门槛')],[31,'两组固定第44步终点，22步仅诊断；开发决定先于新回归生成。'],[32,'空白COMET表示整组无法完整评分。保留全文，禁止截断或删除无法评分的条目。']]){ss.getRange(`A${r}:H${r}`).merge();ss.getRange('A'+r).values=[[t]];ss.getRange(`A${r}:H${r}`).format.rowHeight=42;}
ss.getRange('A34:F34').values=[['范围','比较项','指标','差值','95%下限','95%上限']];ss.getRange('A34:F34').format=header;
const contrasts=[['mixed_minus_batch2_dpo','回放−纯DPO'],['mixed_minus_batch2_sft','回放−原SFT'],['mixed_minus_G_parent','回放−父模型'],['mixed_minus_DeepSeek10','回放−DeepSeek']];
ss.getRange('A35:F50').values=['dev200','regression300'].flatMap(split=>contrasts.flatMap(([key,label])=>['COMET','BLEU'].map(metric=>{const v=summary.splits[split].comparisons[metric].pairs[key];return[split==='dev200'?'开发集':'暴露回归',label,metric,v.delta,...(v.ci95??[null,null])];})));ss.getRange('D35:F50').setNumberFormat('0.00000');ss.getRange('A35:F50').format.rowHeight=40;
const notes=[
 '原G750起点、全32层rank16、学习率1e-6、DPO beta0.1。原44对两遍，平均两条原始梯度后加入独立回放梯度，统一clip1。',
 '回放系数lambda=1预先固定，尚不宣称最优。混合条件增加数据与计算量，差异不能归因于一个纯算法机制。',
 '回放12条图标、10条其他结构、6条长文、16条普通，37组。全部来自原6928训练池，原文、原译和提示不改。',
 '回放与偏好44、开发200、暴露回归300在ID、继承分组及规范化原文上零重合；原SFT已见过，不是新独立训练数据。',
 '可见原文和原译逐条核对后排除20条疑点并留理由；助手判断、原译和规则检查均不等于人工真值，修订一致性未完全证实。',
 '纯DPO44步loss与梯度范数、22/44步全部adapter和Adam均精确复现。复用原500条译文和分数，不能当作新增随机重复。',
 '混合条件最短三损失联合梯度、最长回放CE归一化梯度、原长DPO身份核对、首更新重放和200条原生验证通过。',
 '完整长三图联合探针未执行以控制48GB内存。累计Metal峰值含技术探针，不是正式更新的瞬时占用。',
 '分组配对重采样2000次；DeepSeek包含十轮波动。开发、回归均已多次探索，区间为描述性证据，挑战100保持关闭。',
 '逐条L/M供偏好和评价，数据J/K供复核；新人工输入格保持空白，全部旧内容与评价保留。',
 '标准DPO来源：https://arxiv.org/abs/2305.18290；独立原译CE回放是本地改编试验，不宣称复现特定组合论文。',
 '来源：independent-replay-20261004完整分数、原始译文、44步日志和独立审计；无新API、下载、自动检测或发布。'];
notes.forEach((t,i)=>{const r=i+54;ss.getRange(`A${r}:H${r}`).merge();ss.getRange('A'+r).values=[[t]];ss.getRange(`A${r}:H${r}`).format.rowHeight=42;});
const tr=sheets[1];title(tr,'偏好与独立回放训练轨迹','DPO与回放CE分项损失分别展示。lambda=1，更新前原始梯度统一累加，仅一次裁剪。');tr.getRange('A1:W1').merge();tr.getRange('A2:W2').merge();tr.getRange('A:W').format.columnWidth=17;
tr.getRange('A4:W4').values=[['更新步','偏好原译token','纯DPO损失','混合DPO损失','回放CE','纯DPO梯度','组合梯度','纯DPO秒','混合秒','纯DPO峰值GB','混合峰值GB','纯DPO 9步均值','混合DPO 9步均值','回放CE 9步加权','回放token','验证节点','纯DPO验证loss','混合验证loss','偏好分项梯度','回放分项梯度','分项梯度cosine','组合损失','混合偏好margin']];tr.getRange('A4:W4').format=header;
const logs={},valid={};for(const a of ['control','mixed']){const run=path.join(root,config.arms[a].run);logs[a]=(await fs.readFile(path.join(run,'logs/train_steps.jsonl'),'utf8')).trim().split('\n').map(JSON.parse);if(logs[a].length!==44)throw Error('Missing steps');valid[a]=await Promise.all([0,22,44].map(async n=>(await read(path.join(run,`outputs/valid_step_${String(n).padStart(4,'0')}.json`))).loss));}
tr.getRange('A5:K48').values=logs.control.map((a,i)=>{const b=logs.mixed[i];if(a.step!==b.step||JSON.stringify(a.segment_ids)!==JSON.stringify(b.segment_ids))throw Error('Order mismatch');return[a.step,a.chosen_tokens,a.dpo_loss,b.dpo_loss,b.replay.loss,a.gradient_norm_before_clip,b.gradient_norm_before_clip,a.seconds,b.seconds,a.peak_metal_gb,b.peak_metal_gb];});tr.getRange('A5:W48').format={...body,rowHeight:24};tr.getRange('C5:W48').setNumberFormat('0.0000');
tr.getRange('O5:O48').values=logs.mixed.map(r=>[r.replay_tokens]);tr.getRange('S5:W48').values=logs.mixed.map(r=>[r.replay.dpo_raw_gradient_norm,r.replay.replay_raw_gradient_norm,r.replay.component_gradient_cosine,r.loss,r.preference_margin]);
for(let i=0;i<44;i++){const r=i+5,s=Math.max(5,r-8);tr.getRange(`L${r}:N${r}`).formulas=[[`=AVERAGE(C${s}:C${r})`,`=AVERAGE(D${s}:D${r})`,`=SUMPRODUCT(E${s}:E${r},O${s}:O${r})/SUM(O${s}:O${r})`]];}
tr.getRange('P5:R7').values=[0,22,44].map((n,i)=>[n+'步',valid.control[i],valid.mixed[i]]);tr.getRange('Q5:R7').setNumberFormat('0.00000');tr.freezePanes.freezeRows(4);
for(const[cols,label,start,end,fmt]of [[['A4:A48','L4:L48','M4:M48'],'DPO分项损失：9步均值','X11','AH27','0.000'],[['A4:A48','N4:N48'],'回放CE：9步token加权','X30','AH46','0.000'],[['P4:P7','Q4:Q7','R4:R7'],'全200条原生验证loss','X49','AH65','0.000'],[['A4:A48','F4:F48','G4:G48'],'组合裁剪前梯度范数','X68','AH84','0.0'],[['A4:A48','J4:J48','K4:K48'],'累计Metal峰值 GB','X87','AH103','0.0'],[['A4:A48','S4:S48','T4:T48'],'混合条件各分项梯度范数','X106','AH122','0.00']]){
 const c=tr.charts.add(label==='累计Metal峰值 GB'?'bar':'line',cols.map(x=>tr.getRange(x)));c.title=label;c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};c.yAxis={numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};c.series.items.forEach((s,i)=>s.fill=i===1?'#B4872A':'#2D5278');c.setPosition(start,end);
}
for(const[si,split,n,table]of [[2,'dev200',200,'IndependentReplayDev'],[3,'regression300',300,'IndependentReplayReg']]){
 const sh=sheets[si],rows=await read(path.join(report,split+'.comparison.json'));if(rows.length!==n)throw Error('Population');title(sh,split==='dev200'?'独立回放开发集逐条':'独立回放暴露回归逐条','L列选偏好，M列写评价；保留完整原文、参考和各系统译文。');sh.getRange('A1:R1').merge();sh.getRange('A2:R2').merge();
 sh.getRange('A4:R4').values=[['序号','英文原文','项目参考','父模型','原batch2 SFT','纯DPO','DPO＋独立回放','DeepSeek第1轮','纯DPO COMET','回放COMET','回放减纯DPO','偏好','我的评价','DeepSeek COMET','条目ID','分组ID','文本模块','结构待审系统']];sh.getRange('A4:R4').format=header;
 const order=['G_parent','batch2_sft','batch2_dpo','mixed','DS_01'];const matrix=rows.map((r,i)=>[i+1,r.source,r.reference,...order.map(k=>r.translations[k]),r.COMET.batch2_dpo,r.COMET.mixed,null,null,null,r.COMET.DS_01,r.segment_id,r.group_id,r.module,Object.entries(r.checks).filter(([k,f])=>order.includes(k)&&f.syntax_review_flags.length).map(([k])=>k).join(', ')]);
 sh.getRange(`A5:R${n+4}`).values=matrix.map(r=>r.map(literal));sh.getRange(`K5:K${n+4}`).formulas=rows.map((r,i)=>[r.COMET.mixed==null||r.COMET.batch2_dpo==null?'':`=J${i+5}-I${i+5}`]);sh.getRange(`A5:R${n+4}`).format={...body,rowHeight:140};sh.getRange('A:A').format.columnWidth=7;sh.getRange('B:H').format.columnWidth=44;sh.getRange('I:K').format.columnWidth=18;sh.getRange('L:L').format.columnWidth=23;sh.getRange('M:M').format.columnWidth=44;sh.getRange('N:N').format.columnWidth=19;sh.getRange('O:R').format.columnWidth=29;sh.getRange(`I5:K${n+4}`).setNumberFormat('0.00000');sh.getRange(`N5:N${n+4}`).setNumberFormat('0.00000');sh.getRange(`L5:M${n+4}`).format.fill='#FFF2CC';
 sh.getRange(`L5:L${n+4}`).dataValidation={rule:{type:'list',values:['父模型','原SFT','纯DPO','独立回放','DeepSeek','并列','均需修改']}};sh.tables.add(`A4:R${n+4}`,true,table);sh.freezePanes.freezeRows(4);matrix.forEach((r,i)=>rowHeight(sh,i+5,r.slice(1,8),'R'));
}
const ds=sheets[4],pairs=await read(path.join(root,config.arms.control.package,'preference-pairs.json')),replay=await read(path.join(root,config.replay_package,'review-and-isolation.json'));
title(ds,'偏好44对与独立回放44条','原文与原译不改，助手判断可错；J/K列留给人工复核。偏好与回放不同ID和组。');ds.getRange('A1:K1').merge();ds.getRange('A2:K2').merge();ds.getRange('A4:K4').values=[['序号','英文原文','项目原译','历史负例（仅偏好）','条目ID','用途类别','可见原文核对说明','来源','监督token','我的判断','我的评价']];ds.getRange('A4:K4').format=header;
const replayTokens=await read(path.join(root,config.replay_package,'replay-examples.json')),tokenIndex=new Map(replayTokens.map(r=>[r.segment_id,r.target_tokens]));
const dm=[...pairs.map((r,i)=>[i+1,r.source,r.project_target,r.rejected_candidate,r.segment_id,'偏好 '+r.error_category,r.review_reason,'原44对偏好',r.chosen_target_tokens,null,null]),...replay.rows.map((r,i)=>[i+45,r.source,r.target,null,r.segment_id,'回放 '+r.category,r.review_note,'原6928训练池',tokenIndex.get(r.segment_id),null,null])];ds.getRange('A5:K92').values=dm.map(r=>r.map(literal));ds.getRange('A5:K92').format={...body,rowHeight:140};ds.getRange('A:A').format.columnWidth=7;ds.getRange('B:D').format.columnWidth=50;ds.getRange('E:F').format.columnWidth=29;ds.getRange('G:G').format.columnWidth=44;ds.getRange('H:J').format.columnWidth=21;ds.getRange('K:K').format.columnWidth=44;ds.getRange('J5:K92').format.fill='#FFF2CC';ds.getRange('J5:J92').dataValidation={rule:{type:'list',values:['可用','原译有问题','历史负例不明确','需游戏上下文']}};ds.tables.add('A4:K92',true,'IndependentReplayTraining');ds.freezePanes.freezeRows(4);dm.forEach((r,i)=>rowHeight(ds,i+5,r.slice(1,4).concat(r[6]),'K'));
await fs.writeFile(path.join(dir,'workbook-inspection.ndjson'),(await wb.inspect({kind:'table',range:names[0]+'!A4:H14',include:'values,formulas',tableMaxRows:11,tableMaxCols:8,maxChars:6500})).ndjson);
await fs.writeFile(path.join(dir,'workbook-formula-scan.ndjson'),(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}})).ndjson);
for(const[sh,range,file]of [[names[0],'A1:H10','dev-results.png'],[names[0],'A18:H28','reg-results.png'],[names[0],'A34:F50','intervals.png'],[names[0],'A54:H65','caveats.png'],[names[1],'A1:K8','training-table.png'],[names[1],'X11:AH27','dpo-loss.png'],[names[1],'X30:AH46','replay-loss.png'],[names[1],'X49:AH65','valid-loss.png'],[names[1],'X68:AH84','gradient.png'],[names[1],'X87:AH103','memory.png'],[names[1],'X106:AH122','components.png'],[names[2],'B4:H6','dev.png'],[names[3],'F4:H6','regression.png'],[names[3],'L4:R6','notes.png'],[names[4],'B4:D6','pairs.png'],[names[4],'B49:D51','replay.png'],[names[4],'F49:K51','replay-review.png']])await render(sh,range,file);
// Keep the exporter on the unchanged Artifact Tool workbook. Its automatic
// diagnostic inspection would concatenate all legacy computed styles into one
// oversized string. Use the documented bounded inspection calls instead; the
// separate read-only OOXML verifier still compares every legacy cell/style and
// every new value, formula and chart before the original can be replaced.
await exportBounded(wb,staged);
if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User edited workbook during staging');await preserveViews();
const r={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,sheets:before.sheets.length+5,charts:before.charts+6,appended_new_model_translations:500,reproduced_control_translations_reused:500,new_manual_cells:1176,old_sheets_untouched:true};await write(receipt,r);console.log(JSON.stringify(r));
