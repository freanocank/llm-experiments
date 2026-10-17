import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
const dir=path.dirname(fileURLToPath(import.meta.url));
const workbook=path.resolve(dir,'../workbook-2026-09-22/outputs/export-04/.semantic-dpo-staging.xlsx');
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(workbook));
for(const[sheetName,range,name]of [['语义偏好开发逐条','B68:C68','long-dev'],['语义偏好回归逐条','B28:D28','long-parent-regression'],['语义偏好回归逐条','G28:J28','long-new-regression']]){
 const blob=await wb.render({sheetName,range,scale:1,format:'png'});
 await fs.writeFile(path.join(dir,`${name}.png`),new Uint8Array(await blob.arrayBuffer()));
}
console.log('READ_ONLY_LONG_TEXT_QA_RENDERED');
