import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {FileBlob, SpreadsheetFile} from '@oai/artifact-tool';
const dir=path.dirname(fileURLToPath(import.meta.url));
const staged=path.resolve(dir,'../workbook-2026-09-22/outputs/export-04/.error-token-ul-v9-staging.xlsx');
const receipt=JSON.parse(await fs.readFile(path.join(dir,'workbook-update-receipt.json'),'utf8'));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
if(sha(await fs.readFile(staged))!==receipt.staged_sha256)throw Error('Stage drift');
const book=await SpreadsheetFile.importXlsx(await FileBlob.load(staged));
for(const [sheetName,range,name] of [
 ['错词抑制结果','A34:F40','intervals-with-header'],
 ['错词抑制训练','A1:W2','training-title'],
 ['错词抑制诊断','A1:S2','diagnostic-title'],
 ['错词抑制案例','A1:P2','cases-title'],
 ['错词抑制训练','AK13:AN13','active-ul-row'],
 ['错词抑制训练数据','N4:Q4','mask-header'],
 ...[21,41,52,58].map(r=>['错词抑制训练数据',`N${r}:Q${r}`,`mask-row-${r}`])
]) {
 const blob=await book.render({sheetName,range,scale:1,format:'png'});
 await fs.writeFile(path.join(dir,name+'.png'),new Uint8Array(await blob.arrayBuffer()));
}
if(sha(await fs.readFile(staged))!==receipt.staged_sha256)throw Error('Stage mutated');
console.log('READ_ONLY_EXTRA_RENDER_COMPLETE');
