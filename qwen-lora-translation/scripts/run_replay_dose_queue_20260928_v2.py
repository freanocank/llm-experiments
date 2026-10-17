"""One finite sequential workload. No scheduling or recurring monitoring."""
import fcntl
import json
import os
import subprocess
import traceback
from replay_dose_support_20260928_v2 import *

def main():
    lock=(QUEUE/'queue.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    check_frozen();cfg=read(PROTOCOL);jobs=[]
    for arm in cfg['arms']:jobs.append((f'reconstruct_{arm}',MLX,'run_replay_dose_20260928_v2.py',['reconstruct','--arm',arm]))
    for split in ['dev200','regression300']:
        for arm in cfg['arms']:
            for step in [64,128]:jobs.append((f'{split}_{arm}_{step}',MLX,'run_replay_dose_20260928_v2.py',['decode','--arm',arm,'--step',str(step),'--split',split]))
        jobs.append((f'analyze_{split}',EVAL,'analyze_replay_dose_20260928_v2.py',['--split',split]))
    jobs.append(('audit',EVAL,'verify_replay_dose_20260928_v2.py',[]))
    for name,python,script,args in jobs:
        with (QUEUE/f'{name}.log').open('x') as log:
            child=subprocess.Popen([python,str(ROOT/'scripts'/script),*args],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
            state={'utc':utc(),'stage':name,'queue_pid':os.getpid(),'child_pid':child.pid};save(QUEUE/'state.json',state);print(json.dumps(state),flush=True)
            code=child.wait()
            if code:raise RuntimeError(f'{name} exited {code}; inputs and failure output retained')
    save(QUEUE/'state.json',{'utc':utc(),'stage':'COMPUTE_AND_AUDIT_COMPLETE_ARCHIVE_PENDING','queue_pid':os.getpid(),'child_pid':None})

if __name__=='__main__':
    try:main()
    except BaseException:
        (QUEUE/'failure.txt').write_text(traceback.format_exc())
        state=read(QUEUE/'state.json') if (QUEUE/'state.json').exists() else {};state.update(stage='FAILED',utc=utc());save(QUEUE/'state.json',state);raise
