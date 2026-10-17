import fs from 'node:fs/promises';
import { FileBlob, SpreadsheetFile } from '@oai/artifact-tool';
const root='/workspace/llm-translation-lab/qwen-lora-translation';
const q=root+'/reports/seed44-half-mix-queue-20261014';
const file=root+'/reports/seed44-semantic-20261014/outputs/export-04/Seed44语义优化对照.half-stage.xlsx';
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(file));
const summary=wb.worksheets.getItem('半幅参数平均'),raw=wb.worksheets.getItem('半幅500对照');
const before=summary.getRange('C7').values[0][0],unaffected=summary.getRange('C11').values[0][0];
const original=raw.getRange('K2').values[0][0];
raw.getRange('K2').values=[[original+.01]];wb.recalculate();
const after=summary.getRange('C7').values[0][0];
if(Math.abs(after-before-.01/200)>1e-12)throw Error('Recalculation source dependency failed');
if(summary.getRange('C11').values[0][0]!==unaffected)throw Error('Wrong split changed');
raw.getRange('K2').values=[[original]];wb.recalculate();
if(Math.abs(summary.getRange('C7').values[0][0]-before)>1e-12)throw Error('Restore failed');
await fs.writeFile(q+'/saved-recalculation-check.json',JSON.stringify({status:'PASS',in_memory_disposable_copy_only:true,original_saved_file_not_modified:true,development_records:200,input_delta:.01,expected_mean_delta:.00005,actual_mean_delta:after-before,regression_unchanged:true,restored:true},null,2));
await fs.writeFile(q+'/saved-error-scan.ndjson',(await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:50},maxChars:3000})).ndjson);
for(const [sheetName,range,name] of [
 ['半幅参数平均','A1:H26','saved-half-summary'],
 ['半幅500对照','I1:M5','saved-half-review'],
 ['半幅训练侧','F1:I4','saved-half-side-review'],
 ['训练曲线','I2:Q69','saved-original-native-charts']
]){
 const blob=await wb.render({sheetName,range,scale:1,format:'png'});
 await fs.writeFile(q+'/'+name+'.png',new Uint8Array(await blob.arrayBuffer()));
}
console.log('SAVED_APPENDIX_RECALCULATION_AND_RENDER_PASS');
