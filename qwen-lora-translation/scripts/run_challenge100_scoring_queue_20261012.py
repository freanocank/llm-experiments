"""Finish the authorized fixed evaluation after local Metal generation exits."""
import subprocess
import time
import fcntl
from challenge100_support_20261012 import *

def main():
    lock = (RUN / 'logs/scoring-queue.lock').open('a'); fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    while True:
        state = read(QUEUE / 'local-queue-state.json') if (QUEUE / 'local-queue-state.json').exists() else {}
        if state.get('status') == 'LOCAL_GENERATIONS_COMPLETE' and (RUN / 'outputs/api-complete.json').exists(): break
        ps = subprocess.check_output(['ps', '-axo', 'command='], text=True)
        assert 'run_challenge100_local_queue_20261012.py' in ps, 'Inference queue stopped before completion'
        time.sleep(3)
    ps = subprocess.check_output(['ps', '-axo', 'command='], text=True)
    assert 'scripts/run_challenge100_local_20261012.py --system' not in ps, 'Local model process still active'
    for phase in ('score', 'analyze'):
        with (RUN / f'logs/{phase}.stdout.log').open('x') as log:
            child = subprocess.Popen([str(ROOT / '.venv-eval/bin/python'), str(ROOT / 'scripts/analyze_challenge100_20261012.py'), phase], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            save(QUEUE / 'scoring-queue-state.json', {'status': 'RUNNING', 'phase': phase, 'queue_pid': os.getpid(), 'child_pid': child.pid, 'utc': utc()})
            code = child.wait()
        assert code == 0, 'Scoring or analysis failed; retain the complete log and repair separately'
    save(QUEUE / 'scoring-queue-state.json', {'status': 'COMPUTE_COMPLETE_AUDIT_AND_ARCHIVE_PENDING', 'utc': utc(), 'pid': None})
    event('all_challenge_computation_complete')

if __name__ == '__main__':
    try: main()
    except BaseException:
        failure('finite-scoring-queue')
        raise
