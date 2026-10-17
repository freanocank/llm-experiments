import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
const dir=path.dirname(fileURLToPath(import.meta.url)),root=path.resolve(dir,'../..');
const input=path.join(root,'reports/workbook-2026-09-22/outputs/export-04/.error-span-anchor-staging.xlsx');
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const receipt=JSON.parse(await fs.readFile(path.join(dir,'workbook-update-receipt.json'),'utf8'));
if(digest(await fs.readFile(input))!==receipt.staged_sha256)throw Error('Stage changed');
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(input));
const cases=JSON.parse(await fs.readFile(path.join(root,'reports/error-span-anchor-20261009/case-review.json'),'utf8')).rows;
const idx=cases.findIndex(r=>r.segment_id==='EK2-8e4d5b82409fa460e23d');if(idx<0)throw Error('Missing serve case');
const views=[['局部约束训练','A1:W2','full-training-title.png'],['局部约束训练数据','N58:Q60','selected-focus-text.png'],['局部约束案例',`B${idx+5}:G${idx+5}`,'serve-regression-full.png'],['局部约束案例',`H${idx+5}:K${idx+5}`,'serve-regression-note.png'],['局部约束训练','AK9:AN10','active-focus-table.png'],['局部约束诊断','S5:S6','priority-cache.png']];
for(const[sheet,range,name]of views){const blob=await wb.render({sheetName:sheet,range,scale:1,format:'png'});await fs.writeFile(path.join(dir,name),new Uint8Array(await blob.arrayBuffer()));}
await fs.writeFile(path.join(dir,'extra-render-receipt.json'),JSON.stringify({status:'RENDERED_AWAITING_VISUAL',staged_sha256:receipt.staged_sha256,views},null,2)+'\n');
console.log('SUPPLEMENTAL_VIEWS_RENDERED');
