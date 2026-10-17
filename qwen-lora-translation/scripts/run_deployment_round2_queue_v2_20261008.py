"""Finite serial experiment; no scheduler or recurrent monitoring."""
import os
import subprocess
import traceback
from deployment_round2_support_v2_20261008 import *


def main():
    check_frozen();state=read(QUEUE/'state.json')
    assert state['stage']=='DATA_AND_PROTOCOL_PREPARED_GPU_NOT_RUN'
    state.update(pid=os.getpid(),started_utc=utc(),stage='TECHNICAL_PROBES_THEN_FORMAL_DPO',automatic_monitoring=False)
    save(QUEUE/'state.json',state)
    stages=[
        ('train',MLX,'run_deployment_round2_dpo_v2_20261008.py',['--arm','dpo']),
        ('training_audit',EVAL,'verify_deployment_round2_dpo_v2_20261008.py',['--training-only']),
        ('decode_dev',MLX,'decode_deployment_round2_dpo_v2_20261008.py',['--arm','dpo','--split','dev200']),
        ('analyze_dev',EVAL,'analyze_deployment_round2_dpo_v2_20261008.py',['--split','dev200']),
        ('decode_exposed_regression',MLX,'decode_deployment_round2_dpo_v2_20261008.py',['--arm','dpo','--split','regression300']),
        ('analyze_exposed_regression',EVAL,'analyze_deployment_round2_dpo_v2_20261008.py',['--split','regression300']),
    ]
    for stage,python,module,args in stages:
        state.update(stage=stage,stage_started_utc=utc());save(QUEUE/'state.json',state)
        with (QUEUE/(stage+'.log')).open('x') as f:
            child=subprocess.Popen([str(python),str(ROOT/'scripts'/module),*args],stdout=f,stderr=subprocess.STDOUT,cwd=ROOT)
            state.update(child_pid=child.pid);save(QUEUE/'state.json',state)
            print({'stage':stage,'child_pid':child.pid},flush=True)
            code=child.wait()
        state.update(child_pid=None,last_stage=stage,last_exit_code=code);save(QUEUE/'state.json',state)
        assert code==0,(stage,code)
        check_frozen()
    summary={'scope':read(PROTOCOL)['scope'],'splits':{s:read(REPORT/(s+'.summary.json')) for s in ['dev200','regression300']},
             'dev_selection':read(REPORT/'dev-selection.json'),'full_new_outputs':500,'actual_new_COMET_scores':sum(read(REPORT/(s+'.summary.json'))['actual_new_COMET_scores'] for s in ['dev200','regression300']),
             'challenge_opened':False,'human_review':'NOT_RUN','new_API_calls':0}
    save(REPORT/'summary.json',summary,exclusive=True)
    subprocess.run([str(EVAL),str(ROOT/'scripts/verify_deployment_round2_dpo_v2_20261008.py')],cwd=ROOT,check=True)
    state.update(stage='COMPUTE_AND_INDEPENDENT_AUDIT_COMPLETE_ARCHIVE_PENDING',pid=None,finished_utc=utc());save(QUEUE/'state.json',state)
    print({'status':'COMPUTE_AND_INDEPENDENT_AUDIT_COMPLETE_ARCHIVE_PENDING'},flush=True)

if __name__=='__main__':
    try:main()
    except BaseException:
        text=traceback.format_exc();(QUEUE/'queue-failure.txt').write_text(text)
        state=read(QUEUE/'state.json');state.update(stage='FAILED',failed_utc=utc(),queue_pid_at_failure=os.getpid(),pid=None);save(QUEUE/'state.json',state)
        raise
