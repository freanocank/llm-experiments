"""Finite one-shot independent test queue. No timer, recurrence or new training."""
import fcntl
import subprocess
import time
import traceback
from independent_test_support_20260927 import *

def state(stage,**extra):
    save(QUEUE/'state.json',{'utc':utc(),'queue_pid':os.getpid(),'stage':stage,**extra})
    event('queue_state',stage=stage,**extra)

def run_child(label,command):
    with (QUEUE/f'{label}.log').open('a') as log:
        process=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        state(label,child_pid=process.pid,command=command)
        code=process.wait()
    if code:raise RuntimeError(f'{label} exited {code}; original log and artifacts preserved')

def main():
    lock=(QUEUE/'queue.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    check_frozen();verify(read(RUN/'inputs/analysis-freeze.json')['files'])
    if (QUEUE/'complete.json').exists():raise ValueError('Finite queue already complete; do not rerun')
    manifest=read(RUN/'run-manifest.json');manifest.update(status='running',started_utc=utc(),queue_pid=os.getpid())
    save(RUN/'run-manifest.json',manifest)
    api_log=(QUEUE/'api.log').open('a')
    api=subprocess.Popen([EVAL_PYTHON,'-u',str(ROOT/'scripts/run_independent_api_20260927.py')],cwd=ROOT,stdout=api_log,stderr=subprocess.STDOUT)
    state('started',api_pid=api.pid)
    try:
        for candidate in protocol()['candidates']:
            cell=candidate['system']
            run_child('generate_'+cell,[MLX_PYTHON,'-u',str(ROOT/'scripts/run_independent_local_20260927.py'),'--cell',cell])
        state('waiting_api',api_pid=api.pid)
        code=api.wait()
        if code:raise RuntimeError(f'API exited {code}; no scoring or replacement calls launched')
        for phase in ('score','analyze'):
            run_child(phase,[EVAL_PYTHON,'-u',str(ROOT/'scripts/analyze_independent_test300_20260927.py'),phase])
        check_frozen()
        manifest.update(status='computation_complete_audit_pending',finished_utc=utc())
        save(RUN/'run-manifest.json',manifest)
        save(QUEUE/'complete.json',{'utc':utc(),'status':'COMPUTATION_COMPLETE_AUDIT_AND_ARCHIVE_PENDING',
            'new_training_updates':0,'recurring_automation':False},exclusive=True)
        state('computation_complete_audit_and_archive_pending')
    except BaseException:
        # Let already authorized source-only API requests finish if local work fails.
        # Do not abandon an active paid process: record its PID and explicit state.
        save(QUEUE/f'failure.{os.getpid()}.json',{'utc':utc(),'error':traceback.format_exc(),
            'api_pid':api.pid,'api_returncode':api.poll()},exclusive=True)
        state('failed',api_pid=api.pid,api_returncode=api.poll())
        manifest.update(status='failed',failure_utc=utc());save(RUN/'run-manifest.json',manifest)
        raise
    finally:api_log.close()

if __name__=='__main__':main()
