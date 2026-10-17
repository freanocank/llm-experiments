import fcntl
import os
import subprocess
import traceback
from seed44_half_mix_20261014 import *


def main():
    check_frozen();lock=(QUEUE/'execution.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    state=read(QUEUE/'state.json');assert state['stage']=='CPU_PREPARATION_PASS_GPU_NOT_RUN'
    state.update(pid=os.getpid(),started_utc=utc());save(QUEUE/'state.json',state)
    jobs=[('build',MLX,'seed44_half_mix_20261014.py',['build']),
        ('dev_generation',MLX,'seed44_half_mix_20261014.py',['generate','--split','dev200']),
        ('dev_tokens',MLX,'audit_seed44_half_mix_20261014.py',['tokens','--split','dev200']),
        ('dev_scoring',EVAL,'analyze_seed44_half_mix_20261014.py',['--split','dev200']),
        ('regression_generation',MLX,'seed44_half_mix_20261014.py',['generate','--split','regression300']),
        ('regression_tokens',MLX,'audit_seed44_half_mix_20261014.py',['tokens','--split','regression300']),
        ('regression_scoring',EVAL,'analyze_seed44_half_mix_20261014.py',['--split','regression300']),
        ('full500_audit',EVAL,'audit_seed44_half_mix_20261014.py',['metrics']),
        ('diagnostics',MLX,'seed44_half_mix_20261014.py',['diagnose'])]
    for stage,python,script,args in jobs:
        check_frozen();state.update(stage=stage,stage_started_utc=utc());save(QUEUE/'state.json',state)
        with (QUEUE/f'{stage}.log').open('x') as f:
            child=subprocess.Popen([python,str(ROOT/'scripts'/script),*args],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
            state.update(child_pid=child.pid);save(QUEUE/'state.json',state);print({'stage':stage,'child_pid':child.pid},flush=True);code=child.wait()
        state.update(child_pid=None,last_exit_code=code);save(QUEUE/'state.json',state);assert code==0,(stage,code)
    state.update(stage='COMPUTE_COMPLETE_REVIEW_AND_ARCHIVE_PENDING',pid=None,finished_utc=utc());save(QUEUE/'state.json',state)


if __name__=='__main__':
    try:main()
    except BaseException:
        (QUEUE/'failure.txt').write_text(traceback.format_exc());state=read(QUEUE/'state.json');state.update(stage='FAILED',pid=None,failure_utc=utc());save(QUEUE/'state.json',state);raise
