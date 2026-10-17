"""Explicit resource amendment after isolated long-item measurement; no math change."""
from pathlib import Path
import json,hashlib,datetime,shutil
ROOT=Path(__file__).resolve().parents[1];OLD=ROOT/'reports/ul-gradient-contribution-v2-20261009';OUT=ROOT/'reports/ul-gradient-contribution-v3-20261009'
def read(p):return json.loads(p.read_text())
def item(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def main():
    assert not OUT.exists() and read(OLD/'state.json')['status']=='FAILED'
    plan=read(OLD/'plan.json');r=read(OLD/'job-02/raw-record.json');assert r['optimizer_updates']==0 and 24<r['peak_GiB']<25
    for source in plan['sources']:assert item(Path(source['path']))['sha256']==source['sha256']
    failure={'status':'ISOLATED_LONG_DPO_RESOURCE_FAILURE','peak_GiB':r['peak_GiB'],'failed_record':item(OLD/'job-02/raw-record.json'),
        'failed_full_gradient':r['gradient'],'failure':item(OLD/'job-02/failure.txt'),'formal_updates':0,
        'reason':'Same long DPO needs24.789GiB in a fresh process; does not support retained earlier tensors as the explanation.',
        'completed_jobs':[item(OLD/f'job-{i:02}/result.json') for i in [0,1]],'in_memory_final_digest_of_failed_job':'NOT_SAVED'}
    save(OLD/'failure-inventory.json',failure)
    OUT.mkdir();shutil.copy2(OLD/'inputs.json',OUT/'inputs.json');shutil.copy2(OLD/'jobs.json',OUT/'jobs.json')
    plan.update(status='RESOURCE_AMENDMENT_REGISTERED_BEFORE_NEW_GPU',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),stop_after_observed_peak_GiB=32)
    plan['repair']={'only_change':'Explicit per-process observed memory stopping boundary24to32GiB; still serialized one derivative per process. Precision, formula, masks, tokens, graph, loss/gradient tolerances unchanged.',
        'reason':'Measured isolated394/406token DPO24.789GiB; remaining maximum491/497token pair. 32GiB budget keeps16GiB nominal physical headroom; no claim setting guarantees peak.',
        'failed_attempt':item(OLD/'failure-inventory.json'),'old_plan':item(OLD/'plan.json'),
        'reuse_completed_jobs':[0,1],'new_GPU_jobs':24,'no_retrospective_pass_for_failed_attempts':True}
    plan['sources'] += [item(OLD/'failure-inventory.json'),item(OLD/'plan.json'),item(Path(__file__))]
    reused=[]
    for i in [0,1]:
        source=OLD/f'job-{i:02}';result=read(source/'result.json')
        assert result['initial_parameter_digest']==result['final_parameter_digest'] and result['optimizer_updates']==0
        assert result['peak_GiB']<24
        for name in ['gradient','plan','freeze']:
            f=result[name];assert item(Path(f['path']))['sha256']==f['sha256']
        dest=OUT/f'job-{i:02}';dest.mkdir()
        for name in ['result.json','initial-parameters.json']:shutil.copy2(source/name,dest/name)
        save(dest/'reuse.json',{'status':'REUSED_COMPLETED_FROZEN_ZERO_UPDATE_DERIVATIVE','source':item(source/'result.json'),
            'no_GPU_recompute':True,'mathematical_inputs_and_parameters':'UNCHANGED_ONLY_RESOURCE_BOUNDARY_AMENDED'})
        reused.append(item(dest/'reuse.json'));plan['sources'] += [item(source/'result.json'),item(source/'initial-parameters.json'),result['gradient']]
        if 'full_vocabulary'in result:plan['sources'].append(result['full_vocabulary'])
    save(OUT/'plan.json',plan)
    save(OUT/'cpu-preparation-audit.json',{'status':'PASS','inputs_identical':item(OUT/'inputs.json')['sha256']==item(OLD/'inputs.json')['sha256'],
        'same_numerical_tolerances':True,'new_boundary_GiB':32,'reused':reused,'new_GPU_jobs':24,'GPU_not_yet_run':True})
    save(OUT/'state.json',{'status':'CPU_PREPARED_WITH2_REUSED_JOBS','pid':None,'completed_jobs':2,'new_jobs_completed':0,'optimizer_updates':0})
    (OUT/'README_ZH.md').write_text('梯度贡献诊断v3：隔离单项394/406token DPO仍24.789GiB，v2如实失败。基于实测另登记32GiB单项停止线，保留名义16GiB物理余量；不提高任何数值容差，不改变模型/数据/公式/梯度图。26个逻辑梯度任务中前2个直接复用v2完整且参数前后相同的记录，其余24个单进程串行。主Excel上一训练组已164页244图，未追加本诊断。所有旧失败保留，不追改为通过。\n')
    print(json.dumps({'status':plan['status'],'new_GPU_jobs':24,'reused':2,'boundary_GiB':32}))
if __name__=='__main__':main()
