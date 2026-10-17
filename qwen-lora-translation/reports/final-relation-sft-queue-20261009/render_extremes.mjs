import fs from 'node:fs/promises';
import path from 'node:path';
import {FileBlob,SpreadsheetFile} from '@oai/artifact-tool';
const root='/workspace/llm-translation-lab/qwen-lora-translation',q=root+'/reports/final-relation-sft-queue-20261009',stage=root+'/reports/workbook-2026-09-22/outputs/export-04/.final-relation-staging.xlsx';
const data=JSON.parse(await fs.readFile(q+'/archive-data.json','utf8')),book=await SpreadsheetFile.importXlsx(await FileBlob.load(stage));
const cap=data.sheets[2].rows.findIndex(x=>x[1]==='EK2-ce8d2e9e7d999e4b7d7c')+5,wrong=data.sheets[3].rows.findIndex(x=>x[1]==='EK2-c60240e1fe1ece7fa0da')+5;
const views=[['最后一轮500对照',`E${cap}:F${cap}`,'saved-cap-full.png'],['最后一轮500对照',`I${cap}:O${cap}`,'saved-cap-null-and-stop.png'],['最后一轮案例',`E${wrong}:F${wrong}`,'saved-role-reversal.png'],['最后一轮结果','A14:H14','saved-conclusion.png'],['最后一轮结果','A31:H39','saved-limitations.png']];
for(const[s,r,n]of views){const blob=await book.render({sheetName:s,range:r,scale:1,format:'png'});await fs.writeFile(path.join(q,n),new Uint8Array(await blob.arrayBuffer()));}
await fs.writeFile(q+'/extra-render-views.json',JSON.stringify({views,cap_row:cap,role_reversal_row:wrong},null,2));console.log('EXTRA_VIEWS_RENDERED');
