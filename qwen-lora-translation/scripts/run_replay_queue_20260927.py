"""One finite serial queue. Not a scheduler, heartbeat, or recurring monitor."""
import fcntl
import subprocess
import traceback
from replay_pilot_support_20260927 import *

def main():
    lock=(QUEUE/'queue.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    check_frozen();p=read(PROTOCOL)
    jobs=[(a,MLX,'run_replay_pilot_20260927.py',['--arm',a]) for a in ['random_matched','targeted']]
    jobs += [('analysis',EVAL,'analyze_replay_pilot_20260927.py',[]),('audit',EVAL,'verify_replay_pilot_20260927.py',[])]
    for name,python,script,args in jobs:
        command=[python,str(ROOT/'scripts'/script),*args]
        with (QUEUE/f'{name}.log').open('x') as log:
            child=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
            save(QUEUE/'state.json',{'utc':utc(),'stage':name,'queue_pid':os.getpid(),'child_pid':child.pid})
            print(json.dumps({'job':name,'pid':child.pid}),flush=True)
            code=child.wait()
            if code:raise RuntimeError(f'{name} exited {code}; full log and recovery weights retained')
    save(QUEUE/'state.json',{'utc':utc(),'stage':'COMPUTE_AND_AUDIT_COMPLETE_ARCHIVE_PENDING','queue_pid':os.getpid(),'child_pid':None})

if __name__=='__main__':
    try:main()
    except BaseException:
        (QUEUE/'failure.txt').write_text(traceback.format_exc())
        state=read(QUEUE/'state.json');state.update(stage='FAILED',utc=utc());save(QUEUE/'state.json',state)
        raise
