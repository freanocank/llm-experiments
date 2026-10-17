import fs from 'node:fs/promises';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';
const out='/workspace/llm-translation-lab/qwen-lora-translation/reports/seed44-semantic-20261014/outputs/export-04';
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(out+'/Seed44语义优化对照.stage.xlsx'));
for(const [sheetName,range,name] of [['结果','A1:H12','saved-summary'],['训练曲线','I2:Q69','saved-charts'],['61对偏好','D4:G8','saved-new-reasons'],['500条对照','K1:L6','saved-review-blanks']]){
 const preview=await wb.render({sheetName,range,scale:1,format:'png'});
 await fs.writeFile(out+'/'+name+'.png',new Uint8Array(await preview.arrayBuffer()));
}
console.log('SAVED_WORKBOOK_RELOADED_AND_RENDERED');
