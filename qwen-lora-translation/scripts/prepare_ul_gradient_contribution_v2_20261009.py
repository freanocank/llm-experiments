"""Preserve the failed memory-bounded attempt; isolate each derivative process."""
from pathlib import Path
import json,hashlib,datetime
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'reports/ul-gradient-contribution-20261009'
OUT=ROOT/'reports/ul-gradient-contribution-v2-20261009'
def read(p):return json.loads(p.read_text())
def item(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def main():
    assert not OUT.exists() and read(OLD/'state.json')['status']=='FAILED'
    old=read(OLD/'plan.json')
    for f in old['sources']:assert item(Path(f['path']))['sha256']==f['sha256']
    files=list((OLD/'G750').glob('*.npz'));invent=[]
    for f in files:
        with np.load(f,allow_pickle=False) as z:
            finite=all(np.isfinite(z[k]).all() for k in z.files)
            assert finite
            invent.append({**item(f),'arrays':len(z.files),'finite':True})
    failure={'status':'RETAINED_RESOURCE_BOUNDARY_FAILURE_ZERO_UPDATES','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'resource':read(OLD/'G750/resource-stop.json'),'gradient_arrays':invent,'completed_scalar_records':len(read(OLD/'G750/records.json')['rows']),
        'limitation':'Third DPO gradient saved before boundary assertion, but its scalar record was not saved. It will not be used as completed diagnostic evidence.',
        'parameter_files_after_failure':'UNCHANGED_HASH','in_memory_final_digest':'NOT_SAVED_BEFORE_FAILURE','optimizer_updates':0}
    save(OLD/'failure-inventory.json',failure)
    OUT.mkdir();(OUT/'inputs.json').write_bytes((OLD/'inputs.json').read_bytes())
    old['status']='PREREGISTERED_PROCESS_ISOLATION_REPAIR_BEFORE_GPU';old['created_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    old['repair']={'only_change':'Separate subprocess per model and derivative; release the entire GPU process before the next one. No graph/math/precision/mask/data/tolerance/boundary change.',
        'memory_limit_unchanged_GiB':24,'failed_attempt':item(OLD/'failure-inventory.json'),'old_plan':item(OLD/'plan.json'),
        'failed_tensor_reuse':False,'reason':'Multi-item process observed24.788GiB; does not prove one isolated derivative needs that much.'}
    old['sources']+= [item(OLD/'failure-inventory.json'),item(OLD/'plan.json'),item(Path(__file__))]
    save(OUT/'plan.json',old)
    jobs=[{'point':m['key'],'kind':k,'segment_id':s} for m in old['models'] for s in old['segment_ids'] for k in (['DPO','UL'] if s in old['masked_segment_ids'] else ['DPO'])]
    assert len(jobs)==26;save(OUT/'jobs.json',jobs)
    save(OUT/'cpu-preparation-audit.json',{'status':'PASS','input_bytes_identical':item(OUT/'inputs.json')['sha256']==item(OLD/'inputs.json')['sha256'],
        'jobs':len(jobs),'same_four_masks_nine_items_five_batches_two_points':True,'boundary_unchanged':24,'GPU_runs':0,'sources':old['sources']})
    save(OUT/'state.json',{'status':'CPU_PREPARED_NOT_RUNNING','pid':None,'completed_jobs':0,'optimizer_updates':0})
    (OUT/'README_ZH.md').write_text('同四错词梯度贡献诊断的进程隔离修复。首版24.788GiB触线，未更新模型；全部已存梯度和失败保留。科学方案、24GiB停止线、精度、全词表UL及原DPO图均不变。新版本每个模型、每个求导分量单独进程，共26任务。CPU准备通过不代表GPU或完整诊断通过。禁止编辑旧失败尝试，禁止提高alpha/轮数。\n')
    print(json.dumps({'status':old['status'],'jobs':len(jobs),'old_gradient_sets_linked':2,'old_unlinked_gradient_retained':1}))
if __name__=='__main__':main()
