import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile, Workbook} from '@oai/artifact-tool';
import JSZip from 'jszip';

const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const parent=path.join(root,'reports/workbook-2026-09-22/outputs/export-04');
const input=path.join(parent,'实验记录与译文评价.xlsx'),staged=path.join(parent,'.deployment-error-staging.xlsx');
const report=path.join(root,'reports/deployment-error-dpo-20261008');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=async p=>JSON.parse(await fs.readFile(p,'utf8'));
const write=(p,x)=>fs.writeFile(p,JSON.stringify(x,null,2)+'\n');
const names=['部署难例结果','部署难例训练','部署难例开发逐条','部署难例回归逐条','部署难例数据','部署语料复核'];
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
  // The six new tabs are the only intended worksheet edits. Restore the old
  // worksheet and drawing parts byte-for-byte, including their relationship IDs.
  // This also preserves formula escaping in old chart sources on re-export.
  const preserved=[];
  for(const p of Object.keys(old.files)){
    if(old.files[p].dir||!(p.startsWith('xl/worksheets/')||p.startsWith('xl/drawings/')))continue;
    if(!next.file(p))throw Error('Missing old component '+p);
    next.file(p,await old.file(p).async('uint8array'));preserved.push(p);
  }
  await write(path.join(dir,'legacy-components-restored.json'),{status:'RESTORED_REQUIRES_INDEPENDENT_CHECK',parts:preserved,old_source_sha256:digest(await fs.readFile(input)),utc:new Date().toISOString()});
  await fs.writeFile(staged,await next.generateAsync({type:'nodebuffer',compression:'DEFLATE',compressionOptions:{level:6}}));
}
if(process.argv.includes('--repair-legacy-components')){
 const r=await read(receipt);
 if(r.status!=='STAGED'||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Files changed before preservation repair');
 await preserveViews();r.staged_sha256=digest(await fs.readFile(staged));r.legacy_repaired_utc=new Date().toISOString();await write(receipt,r);console.log('LEGACY_COMPONENTS_RESTORED_NEW_STAGE_REQUIRES_ALL_CHECKS');process.exit(0);
}
if(process.argv.includes('--commit')){
  const r=await read(receipt),v=await read(path.join(dir,'workbook-preservation-check.json')),i=await read(path.join(dir,'workbook-visual-check.json'));
  if(r.status!=='STAGED'||v.status!=='PASS'||i.status!=='PASS'||v.staged_sha256!==r.staged_sha256||i.staged_sha256!==r.staged_sha256||v.source_sha256!==r.prior_sha256||digest(await fs.readFile(input))!==r.prior_sha256||digest(await fs.readFile(staged))!==r.staged_sha256)throw Error('Files changed or checks incomplete');
  const backup=path.join(parent,'.backups','deployment-error-'+new Date().toISOString().replaceAll(':','-')+'.xlsx.bak');
  await fs.copyFile(input,backup,1);await fs.rename(staged,input);Object.assign(r,{status:'COMMITTED',backup,committed_utc:new Date().toISOString(),current_sha256:digest(await fs.readFile(input))});await write(receipt,r);console.log(JSON.stringify(r));process.exit(0);
}
if(process.argv.includes('--verify-saved')){
  const r=await read(receipt),b=await fs.readFile(staged);if(digest(b)!==r.staged_sha256)throw Error('Staged hash changed');
  const saved=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
  for(const[range,name]of [['X11:AH27','dpo-loss'],['X30:AH46','valid-loss'],['X49:AH65','gradient'],['X68:AH84','time'],['X87:AH103','tokens'],['X106:AH122','memory']]){
    const blob=await saved.render({sheetName:names[1],range,scale:1,format:'png'});await fs.writeFile(path.join(dir,`saved-${name}.png`),new Uint8Array(await blob.arrayBuffer()));
  }
  await write(path.join(dir,'workbook-saved-render-check.json'),{status:'RENDERED_AWAITING_VISUAL_CHECK',staged_sha256:r.staged_sha256,charts_rendered:6,utc:new Date().toISOString()});
  console.log('SAVED_WORKBOOK_REIMPORTED_AND_CHARTS_RENDERED');process.exit(0);
}
const sourceSHA=digest(await fs.readFile(input));
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
async function render(sheet,range,file){const b=await wb.render({sheetName:sheet,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,file),new Uint8Array(await b.arrayBuffer()));}
if(process.argv.includes('--inspect')){
 await render('低率难例结果','A1:H10','before-summary.png');await render('低率难例回归逐条','L4:R6','before-review.png');
 await write(path.join(dir,'workbook-before.json'),{source_sha256:sourceSHA,sheets:wb.worksheets.items.map(s=>s.name),charts:wb.worksheets.items.reduce((n,s)=>n+s.charts.items.length,0)});console.log('INSPECTED');process.exit(0);
}
if(!process.argv.includes('--stage'))throw Error('Use --inspect, --stage, --verify-saved or --commit');
const before=await read(path.join(dir,'workbook-before.json'));
if(before.source_sha256!==sourceSHA||names.some(n=>wb.worksheets.items.some(s=>s.name===n)))throw Error('Source changed or sheets already exist');
const audit=await read(path.join(report,'independent-audit.json'));
if(audit.status!=='PASS'||digest(await fs.readFile(audit.summary.path))!==audit.summary.sha256)throw Error('Scientific audit changed');
if((await read(path.join(root,'reports/independent-replay-queue-20261004/control-reproduction-audit.json'))).status!=='PASS')throw Error('Control not reproduced');
const summary=await read(path.join(report,'summary.json')),config=await read(path.join(root,'configs/deployment_error_dpo_20261008.json'));
const font='Helvetica Neue',body={font:{name:font,size:11,color:'#293647'},wrapText:true,verticalAlignment:'top'},header={fill:'#2D5278',font:{name:font,size:11,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',rowHeight:40};
const sheets=names.map(n=>wb.worksheets.add(n));for(const s of sheets)s.showGridLines=false;
function title(s,t,sub){s.getRange('A1').values=[[t]];s.getRange('A1').format={font:{name:font,size:17,bold:true},rowHeight:32};s.getRange('A2').values=[[sub]];s.getRange('A2').format={font:{name:font,size:11},rowHeight:40};}
function literal(t){return typeof t==='string'&&t.startsWith('=')?"'"+t:t;}
function rowHeight(s,row,texts,last){const lines=Math.max(...texts.map(t=>String(t??'').split('\n').reduce((n,x)=>n+Math.max(1,Math.ceil([...x].reduce((a,c)=>a+(c.codePointAt(0)>255?14:7),0)/320)),0)));s.getRange(`A${row}:${last}${row}`).format.rowHeight=Math.min(405,Math.max(140,lines*16+24));}
const systems=['G_parent','batch2_dpo','batch2_sft','expanded58_dpo','deployment53_dpo'];
const labels=['冻结G750','旧44对DPO','旧44对SFT','采样负例58对','部署负例53对'];
const ss=sheets[0];ss.getRange('A1:H70').format={...body,rowHeight:30};ss.getRange('A:A').format.columnWidth=28;ss.getRange('B:D').format.columnWidth=17;ss.getRange('E:H').format.columnWidth=19;
title(ss,'真实部署错误替换DPO','44旧对加9部署错误，替换上一轮14采样对；同G750、LR1e-6和44更新。');ss.getRange('A1:H1').merge();ss.getRange('A2:H2').merge();
for(const[split,start]of [['dev200',4],['regression300',18]]){
 const d=summary.splits[split];ss.getRange(`A${start}:H${start}`).values=[[split==='dev200'?'开发集200条':'已暴露回归300条','COMET','BLEU','chrF','长度截止','空输出','结构待审条数','大规模变量重复']];ss.getRange(`A${start}:H${start}`).format=header;
 ss.getRange(`A${start+1}:H${start+5}`).values=systems.map((k,i)=>[labels[i],...['COMET','BLEU','chrF'].map(m=>d.metrics[m][k]),...['caps','empty','syntax_review_candidates','large_dynamic_repetition'].map(m=>d.diagnostics[k][m])]);
 ss.getRange(`A${start+6}:H${start+6}`).values=[['DeepSeek十轮均值',...['COMET','BLEU','chrF'].map(m=>d.comparisons[m].DeepSeek10_mean),null,null,null,null]];
 ss.getRange(`B${start+1}:B${start+6}`).setNumberFormat('0.00000');ss.getRange(`C${start+1}:D${start+6}`).setNumberFormat('0.000');
}
for(const[r,t]of [[30,'开发筛选：'+(summary.dev_selection.provisional_candidate?'部署53对组通过既定点值门槛':'部署53对组未通过全部门槛')],[31,'两组固定第44步终点，22步仅诊断；开发决定先于新回归生成。'],[32,'空白COMET表示整组无法完整评分。保留全文，禁止截断或删除无法评分的条目。']]){ss.getRange(`A${r}:H${r}`).merge();ss.getRange('A'+r).values=[[t]];ss.getRange(`A${r}:H${r}`).format.rowHeight=42;}
ss.getRange('A34:F34').values=[['范围','比较项','指标','差值','95%下限','95%上限']];ss.getRange('A34:F34').format=header;
const contrasts=[['deployment53_dpo_minus_expanded58_dpo','53对−58对'],['deployment53_dpo_minus_batch2_dpo','53对−旧44对'],['deployment53_dpo_minus_G_parent','53对−G750'],['deployment53_dpo_minus_DeepSeek10','53对−DeepSeek']];
ss.getRange('A35:F50').values=['dev200','regression300'].flatMap(split=>contrasts.flatMap(([key,label])=>['COMET','BLEU'].map(metric=>{const v=summary.splits[split].comparisons[metric].pairs[key];return[split==='dev200'?'开发集':'暴露回归',label,metric,v.delta,...(v.ci95??[null,null])];})));ss.getRange('D35:F50').setNumberFormat('0.00000');ss.getRange('A35:F50').format.rowHeight=40;
const notes=["原G750、全32层rank16、scale20、beta0.1、fresh Adam、LR1e-6；固定第44步。", "原44对逐字段保留，9个部署式实际错误替换原14采样对，合计53个不同词条、24组。", "44更新、88曝光。53条全见，前35条再见，旧44曝光73次、新9曝光15次。", "chosen7731/rejected7533 token，上一轮7557/7312。数量、token与重复频率均变化，不能作单因素因果归因。", "新9对至少5长文、3明确角色或条件错误。完整读64原文原译及60模型输出，30准入、34隔离。", "四单对、三平均梯度、重载重置及首步重放实际通过；平均两条未裁剪梯度后一次clip1。", "开发200与已暴露回归300多次探索。复用旧组和DeepSeek十轮缓存，不是新的独立确认。", "22步只诊断，44步固定末点。开发决定冻结后才生成本轮回归，不按回归重选。", "所有新500输出与COMET评分完整保留，正常EOS，无空译、长度截止或大规模动态重复。", "助手对原译、模型错误的判断不是人工金标；自动结构标记是待审线索，不能当错误率。", "Metal源列I/J保留十进制GB，AI/AJ通过公式换算GiB；累计峰值包括技术探针。", "逐条L/M、数据J/K、语料R/S为空白人工评价栏。原有114页、196图及全部评价保留。"];
notes.forEach((t,i)=>{const r=i+54;ss.getRange(`A${r}:H${r}`).merge();ss.getRange('A'+r).values=[[t]];ss.getRange(`A${r}:H${r}`).format.rowHeight=42;});
const tr=sheets[1];title(tr,'采样58对与部署53对训练轨迹','两组数据、token和曝光频率不同；同44更新，峰值含技术探针。');tr.getRange('A1:W1').merge();tr.getRange('A2:W2').merge();tr.getRange('A:W').format.columnWidth=17;
tr.getRange('A4:W4').values=[['更新步','新组chosen token','旧58对DPO损失','新53对DPO损失','旧58对梯度','新53对梯度','旧58对更新秒','新组更新秒','旧58对峰值GB','新组峰值GB','旧58对chosen token','新组 chosen token','旧58对9步均值','新组 9步均值','旧58对累计秒','新组累计秒','旧58对累计token','新组累计token','验证节点','旧58对验证loss','新组验证loss','新组rejected token','零基线GiB，非模型']];tr.getRange('A4:W4').format=header;
const logs={},valid={};for(const[a,runName]of [['old',config.paired_control.run],['new',config.arms.dpo.run]]){const run=path.join(root,runName);logs[a]=(await fs.readFile(path.join(run,'logs/train_steps.jsonl'),'utf8')).trim().split('\n').map(JSON.parse);if(logs[a].length!==44)throw Error('Missing steps');valid[a]=await Promise.all([0,22,44].map(async n=>(await read(path.join(run,'outputs/valid_step_'+String(n).padStart(4,'0')+'.json'))).loss));}
tr.getRange('A5:L48').values=logs.old.map((a,i)=>{const b=logs.new[i];if(a.step!==b.step)throw Error('Step mismatch');return[a.step,b.chosen_tokens,a.loss,b.loss,a.gradient_norm_before_clip,b.gradient_norm_before_clip,a.seconds,b.seconds,a.peak_metal_gb,b.peak_metal_gb,a.chosen_tokens,b.chosen_tokens];});tr.getRange('A5:W48').format={...body,rowHeight:24};tr.getRange('C5:J48').setNumberFormat('0.0000');
tr.getRange('V5:V48').values=logs.new.map(r=>[r.optimized_rejected_tokens]);tr.getRange('W5:W48').values=Array.from({length:44},()=>[0]);
for(let i=0;i<44;i++){const r=i+5,s=Math.max(5,r-8);tr.getRange('M'+r+':R'+r).formulas=[['=AVERAGE(C'+s+':C'+r+')','=AVERAGE(D'+s+':D'+r+')','=SUM(G5:G'+r+')','=SUM(H5:H'+r+')','=SUM(K5:K'+r+')','=SUM(L5:L'+r+')']];}
tr.getRange('M5:P48').setNumberFormat('0.0000');tr.getRange('Q5:R48').setNumberFormat('#,##0');tr.getRange('S5:U7').values=[0,22,44].map((n,i)=>[n+'步',valid.old[i],valid.new[i]]);tr.getRange('T5:U7').setNumberFormat('0.00000');tr.freezePanes.freezeRows(4);
tr.getRange('AI4:AJ4').values=[['旧58对峰值 GiB','新53对峰值 GiB']];
for(let r=5;r<=48;r++)tr.getRange('AI'+r+':AJ'+r).formulas=[['=I'+r+'*1000000000/1073741824','=J'+r+'*1000000000/1073741824']];
tr.getRange('AI5:AJ48').setNumberFormat('0.000');
for(const[cols,label,start,end,fmt]of [[['A4:A48','M4:M48','N4:N48'],'DPO损失：9步均值','X11','AH27','0.000'],[['S4:S7','T4:T7','U4:U7'],'全200条原生验证loss','X30','AH46','0.000'],[['A4:A48','E4:E48','F4:F48'],'裁剪前梯度范数','X49','AH65','0.0'],[['A4:A48','O4:O48','P4:P48'],'更新累计秒','X68','AH84','0.0'],[['A4:A48','Q4:Q48','R4:R48'],'原译监督token累计','X87','AH103','#,##0'],[['A4:A48','AJ4:AJ48','W4:W48'],'累计Metal峰值 GiB','X106','AH122','0.0']]){
 const c=tr.charts.add(label==='累计Metal峰值 GiB'?'bar':'line',cols.map(x=>tr.getRange(x)));c.title=label;c.titleTextStyle.typeface=font;c.titleTextStyle.fontSize=13;c.legend={position:'bottom',textStyle:{typeface:font,fontSize:10}};c.xAxis={axisType:'textAxis',textStyle:{typeface:font,fontSize:10}};c.yAxis={numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:10}};c.series.items.forEach((s,i)=>{const color=c.type==='bar'?(i===0?'#B4872A':'#888888'):(i===1?'#B4872A':'#2D5278');s.fill=color;if(c.type==='line')s.line={fill:color,style:'solid',width:2};});c.setPosition(start,end);
}
for(const[si,split,n,table]of [[2,'dev200',200,'DeploymentCoverageDev'],[3,'regression300',300,'DeploymentCoverageReg']]){
 const sh=sheets[si],rows=await read(path.join(report,split+'.comparison.json'));if(rows.length!==n)throw Error('Population');title(sh,split==='dev200'?'部署难例开发集逐条':'部署难例暴露回归逐条','L列选偏好，M列写评价；保留完整原文、参考和各系统译文。');sh.getRange('A1:R1').merge();sh.getRange('A2:R2').merge();
 sh.getRange('A4:R4').values=[['序号','英文原文','项目参考','父模型','旧44对DPO','采样58对','部署53对','DeepSeek第1轮','58对 COMET','53对 COMET','53对减58对','偏好','我的评价','DeepSeek COMET','条目ID','分组ID','文本模块','结构待审系统']];sh.getRange('A4:R4').format=header;
 const order=['G_parent','batch2_dpo','expanded58_dpo','deployment53_dpo','DS_01'];const matrix=rows.map((r,i)=>[i+1,r.source,r.reference,...order.map(k=>r.translations[k]),r.COMET.expanded58_dpo,r.COMET.deployment53_dpo,null,null,null,r.COMET.DS_01,r.segment_id,r.group_id,r.module,Object.entries(r.checks).filter(([k,f])=>order.includes(k)&&f.syntax_review_flags.length).map(([k])=>k).join(', ')]);
 sh.getRange(`A5:R${n+4}`).values=matrix.map(r=>r.map(literal));sh.getRange(`K5:K${n+4}`).formulas=rows.map((r,i)=>[r.COMET.deployment53_dpo==null||r.COMET.expanded58_dpo==null?'':`=J${i+5}-I${i+5}`]);sh.getRange(`A5:R${n+4}`).format={...body,rowHeight:140};sh.getRange('A:A').format.columnWidth=7;sh.getRange('B:H').format.columnWidth=44;sh.getRange('I:K').format.columnWidth=18;sh.getRange('L:L').format.columnWidth=23;sh.getRange('M:M').format.columnWidth=44;sh.getRange('N:N').format.columnWidth=19;sh.getRange('O:R').format.columnWidth=29;sh.getRange(`I5:K${n+4}`).setNumberFormat('0.00000');sh.getRange(`N5:N${n+4}`).setNumberFormat('0.00000');sh.getRange(`L5:M${n+4}`).format.fill='#FFF2CC';
 sh.getRange(`L5:L${n+4}`).dataValidation={rule:{type:'list',values:['父模型','旧44对','58对','53对','DeepSeek','并列','均需修改']}};sh.tables.add(`A4:R${n+4}`,true,table);sh.freezePanes.freezeRows(4);matrix.forEach((r,i)=>rowHeight(sh,i+5,r.slice(1,8),'R'));
}
const ds=sheets[4],pairs=await read(path.join(root,config.arms.dpo.package,'preference-pairs.json'));if(pairs.length!==53)throw Error('Missing training data');
title(ds,'53对真实偏好数据','原44对与9部署负例；原译和实际输出不改，助手复核不是人工金标。J/K列留给人工复核。');ds.getRange('A1:K1').merge();ds.getRange('A2:K2').merge();ds.getRange('A4:K4').values=[['序号','英文原文','项目原译','实际模型负例','条目ID','错误类别','可见原文核对说明','数据来源','原译监督token','我的判断','我的评价']];ds.getRange('A4:K4').format=header;
const acceptedMap=new Map((await read(path.join(root,'reports/deployment-error-mining-20261008/accepted-candidates.json'))).map(r=>[r.segment_id,r.review]));
const dm=pairs.map((r,i)=>{const review=acceptedMap.get(r.segment_id),category=r.error_category??review?.error_type,reason=r.review_reason??review?.reason_zh;if(!category||!reason)throw Error('Missing source review '+r.segment_id);return[i+1,r.source,r.project_target,r.rejected_candidate,r.segment_id,category,reason,r.coverage_origin==='legacy44'?'原44对偏好':'新增9对实际greedy',r.chosen_target_tokens,null,null];});ds.getRange('A5:K57').values=dm.map(r=>r.map(literal));ds.getRange('A5:K57').format={...body,rowHeight:140};ds.getRange('A:A').format.columnWidth=7;ds.getRange('B:D').format.columnWidth=50;ds.getRange('E:F').format.columnWidth=29;ds.getRange('G:G').format.columnWidth=44;ds.getRange('H:J').format.columnWidth=21;ds.getRange('K:K').format.columnWidth=44;ds.getRange('J5:K57').format.fill='#FFF2CC';ds.getRange('J5:J57').dataValidation={rule:{type:'list',values:['可用','原译有问题','负例不明确','需游戏上下文']}};ds.tables.add('A4:K57',true,'DeploymentCoverageTraining');ds.freezePanes.freezeRows(4);dm.forEach((r,i)=>rowHeight(ds,i+5,r.slice(1,4).concat(r[6]),'K'));

const mining=path.join(root,'reports/deployment-error-mining-20261008');
const sources=await read(path.join(mining,'source-candidates.json'));
const sr=(await read(path.join(mining,'source-review.json'))).rows;
const pr=(await read(path.join(mining,'preference-review.json'))).rows;
const outputs=(await fs.readFile(path.join(mining,'generated-candidates.jsonl'),'utf8')).trim().split('\n').map(JSON.parse);
if(sources.length!==64||sr.length!==64||pr.length!==60||outputs.length!==60)throw Error('Missing mining records');
const ms=sheets[5];title(ms,'64条语料与60条完整模型输出','30条准入，34条隔离；全部助手理由保留，R/S列供人工复核。');ms.getRange('A1:U1').merge();ms.getRange('A2:U2').merge();
ms.getRange('A4:U4').values=[['序号','英文原文','项目原译','G750完整输出','冻结44对DPO完整输出','原译复核决定','原译复核理由','G750输出判断','44对DPO输出判断','G750判断依据','44对DPO判断依据','选择为新偏好对','原文词数','曾参与6928条SFT','条目ID','分组ID','新偏好对源文依据','我的判断','我的评价','G750停止原因','44对DPO停止原因']];ms.getRange('A4:U4').format=header;
const mm=sources.map((s,i)=>{const id=s.row.segment_id,review=sr.find(x=>x.segment_id===id);if(!review)throw Error('Source identity');const oo=['G_parent','batch2_dpo'].map(arm=>outputs.find(x=>x.segment_id===id&&x.arm===arm)),rr=['G_parent','batch2_dpo'].map(arm=>pr.find(x=>x.segment_id===id&&x.arm===arm));const selected=rr.find(x=>x?.selected);return[i+1,s.row.source,s.row.target,oo[0]?.raw_text??null,oo[1]?.raw_text??null,review.decision,review.reason_zh,rr[0]?.decision??null,rr[1]?.decision??null,rr[0]?.reason_zh??null,rr[1]?.reason_zh??null,selected?'是':'否',review.source_words,review.already_in_6928_SFT,id,review.group_id,selected?.source_evidence??null,null,null,oo[0]?.stop_reason??null,oo[1]?.stop_reason??null];});
ms.getRange('A5:U68').values=mm.map(r=>r.map(literal));ms.getRange('A5:U68').format={...body,rowHeight:140};ms.getRange('A:A').format.columnWidth=7;ms.getRange('B:E').format.columnWidth=50;ms.getRange('F:F').format.columnWidth=25;ms.getRange('G:G').format.columnWidth=44;ms.getRange('H:I').format.columnWidth=32;ms.getRange('J:K').format.columnWidth=44;ms.getRange('L:N').format.columnWidth=20;ms.getRange('O:P').format.columnWidth=29;ms.getRange('Q:Q').format.columnWidth=44;ms.getRange('R:R').format.columnWidth=25;ms.getRange('S:S').format.columnWidth=44;ms.getRange('T:U').format.columnWidth=19;ms.getRange('R5:S68').format.fill='#FFF2CC';ms.getRange('R5:R68').dataValidation={rule:{type:'list',values:['保留','隔离','需要游戏上下文','译文存在实质错误']}};ms.tables.add('A4:U68',true,'DeploymentMiningReview');ms.freezePanes.freezeRows(4);mm.forEach((r,i)=>rowHeight(ms,i+5,r.slice(1,5).concat(r[6],r[9],r[10],r[16]),'U'));

wb.recalculate();
await fs.writeFile(path.join(dir,'workbook-inspection.ndjson'),(await wb.inspect({kind:'table',range:names[0]+'!A4:H14',include:'values,formulas',tableMaxRows:11,tableMaxCols:8,maxChars:6500})).ndjson);
await fs.writeFile(path.join(dir,'workbook-formula-scan.ndjson'),(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20}})).ndjson);
for(const[sh,range,file]of [[names[0],'A1:H10','dev-results.png'],[names[0],'A18:H28','reg-results.png'],[names[0],'A34:F50','intervals.png'],[names[0],'A54:H65','caveats.png'],[names[1],'A1:K8','training-table.png'],[names[1],'X11:AH27','dpo-loss.png'],[names[1],'X30:AH46','valid-loss.png'],[names[1],'X49:AH65','gradient.png'],[names[1],'X68:AH84','time.png'],[names[1],'X87:AH103','tokens.png'],[names[1],'X106:AH122','memory.png'],[names[2],'B4:H6','dev.png'],[names[3],'F4:H6','regression.png'],[names[3],'L4:R6','notes.png'],[names[4],'B4:D6','pairs.png'],[names[4],'B9:D11','new-pairs.png'],[names[5],'B4:E6','mining-texts.png'],[names[5],'F4:K6','mining-reasons.png'],[names[5],'Q4:U6','mining-review.png'],[names[4],'F9:K11','new-pairs-review.png']])await render(sh,range,file);
// Keep the exporter on the unchanged Artifact Tool workbook. Its automatic
// diagnostic inspection would concatenate all legacy computed styles into one
// oversized string. Use the documented bounded inspection calls instead; the
// separate read-only OOXML verifier still compares every legacy cell/style and
// every new value, formula and chart before the original can be replaced.
await exportBounded(wb,staged);
if(digest(await fs.readFile(input))!==sourceSHA)throw Error('User edited workbook during staging');await preserveViews();
const r={status:'STAGED',staged_utc:new Date().toISOString(),prior_sha256:sourceSHA,staged_sha256:digest(await fs.readFile(staged)),new_sheets:names,sheets:before.sheets.length+6,charts:before.charts+6,appended_new_model_translations:500,historical_control_translations_reused:500,new_manual_cells:1234,old_sheets_untouched:true};await write(receipt,r);console.log(JSON.stringify(r));
