"""Finite serial local inference queue; not a recurring monitor or training task."""
import os
import subprocess
import time
import fcntl
from challenge100_support_20261012 import *

def main():
    lock = (RUN / 'logs/local-queue.lock').open('a'); fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    while not (RUN / 'outputs/seed44.complete.json').exists():
        ps = subprocess.check_output(['ps', '-p', '96758', '-o', 'command='], text=True).strip()
        assert 'run_challenge100_local_20261012.py --system seed44' in ps, 'First inference exited without completion'
        time.sleep(2)
    verify(read(RUN / 'outputs/seed44.complete.json')['files'])
    # Wait for its complete-file writer to release the Metal process.
    while subprocess.run(['ps', '-p', '96758'], stdout=subprocess.DEVNULL).returncode == 0: time.sleep(1)
    for key in ('sft', 'base'):
        complete = RUN / f'outputs/{key}.complete.json'
        if complete.exists(): verify(read(complete)['files']); continue
        log_path = RUN / f'logs/{key}.stdout.log'
        with log_path.open('x') as log:
            child = subprocess.Popen(['/home/researcher/venvs/mlx-vlm/bin/python', str(ROOT / 'scripts/run_challenge100_local_20261012.py'), '--system', key], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            save(QUEUE / 'local-queue-state.json', {'status': 'RUNNING', 'key': key, 'queue_pid': os.getpid(), 'child_pid': child.pid, 'utc': utc()})
            code = child.wait()
        assert code == 0, f'{key} inference failed; full log retained'
        verify(read(complete)['files'])
    save(QUEUE / 'local-queue-state.json', {'status': 'LOCAL_GENERATIONS_COMPLETE', 'utc': utc(), 'pid': None, 'systems': 3, 'outputs': 300})
    event('all_local_generation_complete', systems=3, outputs=300)

if __name__ == '__main__':
    try: main()
    except BaseException:
        failure('finite-local-queue')
        raise
