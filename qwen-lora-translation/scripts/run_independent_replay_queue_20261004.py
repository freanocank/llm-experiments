"""One finite serial experiment queue; no heartbeat or recurring detector."""
import fcntl
import json
import os
import subprocess
import traceback
from independent_replay_support_20261004 import *


def main():
    lock = (QUEUE / 'queue.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    check_frozen()
    assert read(QUEUE / 'preflight.json')['status'] == 'PASS'
    cfg = read(PROTOCOL)
    jobs = [(f'train_{arm}', MLX, 'run_independent_replay_20261004.py', ['--arm', arm]) for arm in cfg['arms']]
    jobs.append(('training_audit', EVAL, 'verify_independent_replay_20261004.py', ['--training-only']))
    for split in ['dev200', 'regression300']:
        for arm in cfg['generated_arms']:
            jobs.append((f'decode_{split}_{arm}', MLX, 'decode_independent_replay_20261004.py', ['--arm', arm, '--split', split]))
        jobs.append((f'analyze_{split}', EVAL, 'analyze_independent_replay_20261004.py', ['--split', split]))
    jobs.append(('final_audit', EVAL, 'verify_independent_replay_20261004.py', []))
    for name, python, script, args in jobs:
        with (QUEUE / f'{name}.log').open('x') as log:
            child = subprocess.Popen([python, str(ROOT / 'scripts' / script), *args], cwd=ROOT,
                                     stdout=log, stderr=subprocess.STDOUT)
            state = {'utc': utc(), 'stage': name, 'queue_pid': os.getpid(), 'child_pid': child.pid}
            save(QUEUE / 'state.json', state)
            print(json.dumps(state), flush=True)
            code = child.wait()
            if code:
                raise RuntimeError(f'{name} exited {code}; full failed attempt preserved')
    save(QUEUE / 'state.json', {'utc': utc(), 'stage': 'COMPUTE_AND_AUDIT_COMPLETE_ARCHIVE_PENDING',
                              'queue_pid': os.getpid(), 'child_pid': None})


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        (QUEUE / 'failure.txt').write_text(traceback.format_exc())
        state = read(QUEUE / 'state.json')
        state.update(stage='FAILED', utc=utc())
        save(QUEUE / 'state.json', state)
        raise
