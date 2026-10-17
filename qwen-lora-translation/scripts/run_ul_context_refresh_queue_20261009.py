"""Finite serial queue for one preregistered endpoint; no retries or reselection."""
import os
import subprocess
import traceback
from ul_context_refresh_support_20261009 import *

def main():
    check_frozen();state=read(QUEUE/'state.json')
    assert state['status']=='CPU_IMPLEMENTATION_FROZEN_TECHNICAL_PROBES_PENDING' and state['pid'] is None
    assert read(QUEUE/'implementation-cpu-audit.json')['status']=='PASS'
    state.update(status='RUNNING',stage='TECHNICAL_PROBES',pid=os.getpid(),started_utc=utc());save(QUEUE/'state.json',state)
    stages=[
        ('train',MLX,'run_ul_context_refresh_dpo_20261009.py',['--arm','dpo']),
        ('training_audit',EVAL,'verify_ul_context_refresh_20261009.py',['--training-only']),
        ('decode_dev',MLX,'decode_ul_context_refresh_20261009.py',['--arm','dpo','--split','dev200']),
        ('analyze_dev',EVAL,'analyze_ul_context_refresh_20261009.py',['--split','dev200']),
        ('decode_regression',MLX,'decode_ul_context_refresh_20261009.py',['--arm','dpo','--split','regression300']),
        ('analyze_regression',EVAL,'analyze_ul_context_refresh_20261009.py',['--split','regression300'])]
    for stage,python,module,args in stages:
        state.update(stage=stage,stage_started_utc=utc());save(QUEUE/'state.json',state)
        with (QUEUE/(stage+'.log')).open('x') as log:
            child=subprocess.Popen([str(python),str(ROOT/'scripts'/module),*args],stdout=log,stderr=subprocess.STDOUT,cwd=ROOT)
            state.update(child_pid=child.pid);save(QUEUE/'state.json',state);print({'stage':stage,'pid':child.pid},flush=True)
            code=child.wait()
        state.update(child_pid=None,last_exit_code=code,last_stage=stage);save(QUEUE/'state.json',state)
        assert code==0,(stage,code)
        check_frozen()
    save(REPORT/'summary.json',{'scope':read(PROTOCOL)['scope'],
        'splits':{s:read(REPORT/(s+'.summary.json')) for s in ['dev200','regression300']},
        'dev_selection':read(REPORT/'dev-selection.json'),'full_new_outputs':500,'actual_new_COMET_scores':500,
        'challenge_opened':False,'human_review':'NOT_RUN','new_API_calls':0},exclusive=True)
    for python,module in [(EVAL,'verify_ul_context_refresh_20261009.py'),(MLX,'audit_ul_context_refresh_outputs_20261009.py')]:
        with (QUEUE/(module+'.log')).open('x') as log:
            subprocess.run([str(python),str(ROOT/'scripts'/module)],stdout=log,stderr=subprocess.STDOUT,cwd=ROOT,check=True)
    state.update(status='COMPUTE_COMPLETE_REVIEW_AND_ARCHIVE_PENDING',stage='COMPUTE_AND_INDEPENDENT_AUDIT_COMPLETE',pid=None,finished_utc=utc())
    save(QUEUE/'state.json',state);print(state['status'],flush=True)

if __name__=='__main__':
    try:main()
    except BaseException:
        (QUEUE/'queue-failure.txt').write_text(traceback.format_exc())
        state=read(QUEUE/'state.json');state.update(status='FAILED',pid=None,failed_utc=utc());save(QUEUE/'state.json',state)
        raise
