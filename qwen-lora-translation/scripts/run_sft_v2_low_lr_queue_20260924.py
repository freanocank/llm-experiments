#!/usr/bin/env python3
"""One finite queued experiment, using a process-exit event rather than a timer."""
import fcntl
from contextlib import closing
import json
import os
from pathlib import Path
import re
import select
import signal
import subprocess
import traceback

from sft_support import sha, utc, write_json

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / 'reports/sft-v2-low-lr-queue-20260924'


def state(stage, **details):
    row = {'utc': utc(), 'stage': stage, 'queue_pid': os.getpid(), **details}
    write_json(QUEUE / 'state.json', row)
    with (QUEUE / 'events.jsonl').open('a') as stream:
        stream.write(json.dumps(row, ensure_ascii=False) + '\n')
    print(json.dumps(row, ensure_ascii=False), flush=True)


def process_identity(pid):
    result = subprocess.run(['ps', '-p', str(pid), '-o', 'lstart=', '-o', 'command='], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def await_upstream(upstream):
    identity = process_identity(upstream['pid'])
    if identity is None:
        state('UPSTREAM_ALREADY_EXITED')
        return
    if identity != upstream['process_identity']:
        raise ValueError('Upstream PID was reused; refuse to infer completion')
    with closing(select.kqueue()) as events:
        change = select.kevent(upstream['pid'], filter=select.KQ_FILTER_PROC,
            flags=select.KQ_EV_ADD | select.KQ_EV_ONESHOT, fflags=select.KQ_NOTE_EXIT)
        try:
            events.control([change], 0, 0)
        except ProcessLookupError:
            return
        state('WAITING_FOR_G_EXIT_EVENT', upstream_pid=upstream['pid'],
              GPU_work='NONE', recurring_monitor=False)
        event = events.control(None, 1, None)
        if not event or not event[0].fflags & select.KQ_NOTE_EXIT:
            raise ValueError('Unexpected process event')
    state('UPSTREAM_PROCESS_EXITED')


def check_frozen(plan):
    for item in plan['frozen_files']:
        if sha(ROOT / item['path']) != item['sha256']:
            raise ValueError('Queued source changed: ' + item['path'])


def check_gpu_idle():
    listing = subprocess.check_output(['ps', '-axo', 'pid=,command='], text=True)
    patterns = ('run_metricx_grpo_v2_rank16_20260924.py --mode', 'grpo_native_eval.py --request',
                'metricx_reward_worker.py --device', 'grpo_reward_worker.py --',
                'run_sft_v2_rank16_epochs_20260924.py --protocol',
                'run_sft_v2_low_lr_20260924.py --protocol',
                'run_expanded_sft_depth32_v2.py --protocol')
    active = [line.strip() for line in listing.splitlines() if any(p in line for p in patterns)]
    if active:
        raise ValueError('Another project GPU worker still runs: ' + repr(active))
    pressure = subprocess.check_output(['memory_pressure', '-Q'], text=True)
    match = re.search(r'memory free percentage:\s*(\d+)%', pressure)
    if not match or int(match[1]) < 30:
        raise ValueError('Insufficient available unified memory; preserve pending run')
    return int(match[1])


def interrupted(signum, frame):
    raise KeyboardInterrupt('Queue received signal ' + str(signum))


def main():
    lock = (QUEUE / 'queue.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if (QUEUE / 'events.jsonl').exists():
        raise ValueError('Attempt already started; use a versioned recovery')
    plan = json.loads((QUEUE / 'plan.json').read_text())
    child = None
    try:
        check_frozen(plan)
        await_upstream(plan['upstream'])
        upstream_result = ROOT / plan['upstream']['completion_file']
        if json.loads(upstream_result.read_text())['status'] != 'G_COMPUTE_COMPLETE_ARCHIVE_PENDING':
            raise ValueError('Upstream G failed or remains incomplete; low-LR not started')
        for phase in plan['phases']:
            check_frozen(plan)
            if phase.get('GPU_work'):
                state('GPU_START_GATE_PASSED', name=phase['name'], memory_free_percent=check_gpu_idle())
            env = {**os.environ, 'MLX_ENABLE_TF32': '1', 'HF_HUB_OFFLINE': '1',
                'TRANSFORMERS_OFFLINE': '1', 'TOKENIZERS_PARALLELISM': 'false', 'OMP_NUM_THREADS': '4'}
            with (QUEUE / (phase['name'] + '.log')).open('x') as log:
                child = subprocess.Popen(phase['command'], cwd=ROOT, env=env,
                    stdout=log, stderr=subprocess.STDOUT)
                state('PROCESS_RUNNING', name=phase['name'], pid=child.pid, command=phase['command'])
                code = child.wait()
            if code:
                raise RuntimeError(phase['name'] + ' failed with exit code ' + str(code))
            completion = ROOT / phase['completion_file']
            if json.loads(completion.read_text()).get(phase['completion_key']) != phase['completion_value']:
                raise ValueError('Completion check failed: ' + phase['name'])
            state('PHASE_COMPLETE', name=phase['name'], completion_sha256=sha(completion))
        write_json(QUEUE / 'result.json', {'status': 'LOW_LR_COMPUTE_AND_AUDIT_COMPLETE_ARCHIVE_PENDING',
            'utc': utc(), 'report': plan['report'], 'test_challenge': 'NOT_USED',
            'recurring_monitor': False, 'conditional_future_training': 'NOT_STARTED'})
        state('LOW_LR_COMPUTE_AND_AUDIT_COMPLETE_ARCHIVE_PENDING')
    except BaseException as error:
        failure = traceback.format_exc()
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)
            try:
                child.wait(timeout=45)
            except subprocess.TimeoutExpired:
                child.terminate()
                child.wait(timeout=15)
        (QUEUE / 'failure.txt').write_text(failure)
        write_json(QUEUE / 'result.json', {'status': 'FAILED', 'utc': utc(), 'message': str(error)})
        state('FAILED', error=type(error).__name__, message=str(error))
        raise


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    main()
