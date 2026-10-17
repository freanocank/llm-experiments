#!/usr/bin/env python3
"""One finite serial experiment, without recurring wakeups or new API calls."""
import fcntl
import os
import subprocess
import traceback

from seed44_semantic_support_20261014 import *


def main():
    check_frozen()
    lock=(QUEUE/'execution.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    state=read(QUEUE/'state.json');assert state['stage']=='CPU_PREPARATION_PASS_GPU_NOT_RUN'
    state.update(stage='STARTING',pid=os.getpid(),started_utc=utc());save(QUEUE/'state.json',state)
    jobs=[
        ('training',MLX,'run_seed44_semantic_20261014.py',['--arm','dpo']),
        ('training_audit',EVAL,'audit_seed44_semantic_20261014.py',['training']),
        ('dev_generation',MLX,'evaluate_seed44_semantic_20261014.py',['generate','--split','dev200']),
        ('dev_tokens',MLX,'audit_seed44_semantic_20261014.py',['tokens','--split','dev200']),
        ('dev_scoring',EVAL,'evaluate_seed44_semantic_20261014.py',['analyze','--split','dev200']),
        ('regression_generation',MLX,'evaluate_seed44_semantic_20261014.py',['generate','--split','regression300']),
        ('regression_tokens',MLX,'audit_seed44_semantic_20261014.py',['tokens','--split','regression300']),
        ('regression_scoring',EVAL,'evaluate_seed44_semantic_20261014.py',['analyze','--split','regression300']),
        ('full500_audit',EVAL,'audit_seed44_semantic_20261014.py',['metrics']),
        ('training_side_diagnostics',MLX,'evaluate_seed44_semantic_20261014.py',['diagnose']),
    ]
    for stage,python,module,args in jobs:
        check_frozen();state.update(stage=stage,stage_started_utc=utc());save(QUEUE/'state.json',state)
        with (QUEUE/f'{stage}.log').open('x') as log:
            child=subprocess.Popen([python,str(ROOT/'scripts'/module),*args],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
            state.update(child_pid=child.pid);save(QUEUE/'state.json',state)
            print({'stage':stage,'child_pid':child.pid},flush=True)
            code=child.wait()
        state.update(child_pid=None,last_exit_code=code);save(QUEUE/'state.json',state)
        assert code==0,(stage,code)
    check_frozen()
    save(REPORT/'compute-complete.json',{'utc':utc(),'status':'COMPUTE_COMPLETE_SEMANTIC_REVIEW_PLOTS_ARCHIVE_PENDING',
        'training_updates':44,'full_evaluation_outputs':500,'full_COMET_scores':500,'training_side_outputs':24,
        'new_API_calls':0,'automatic_followup':False},exclusive=True)
    state.update(stage='COMPUTE_COMPLETE_REVIEW_AND_ARCHIVE_PENDING',pid=None,finished_utc=utc());save(QUEUE/'state.json',state)


if __name__=='__main__':
    try:main()
    except BaseException:
        error=traceback.format_exc();(QUEUE/'queue-failure.txt').write_text(error)
        state=read(QUEUE/'state.json');state.update(stage='FAILED',failure_utc=utc(),pid=None)
        save(QUEUE/'state.json',state)
        raise
