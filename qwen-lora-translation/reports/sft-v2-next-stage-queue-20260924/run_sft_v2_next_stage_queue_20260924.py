#!/usr/bin/env python3
"""Serial continuation and independent rank32 development experiments."""
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time
import traceback

from sft_support import sha, utc, write_json

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / 'reports/sft-v2-next-stage-queue-20260924'
POLICY = '/home/researcher/venvs/mlx-vlm/bin/python'
EVAL = str(ROOT / '.venv-eval/bin/python')
ENV = {**os.environ, 'MLX_ENABLE_TF32': '1', 'HF_HUB_OFFLINE': '1',
       'TRANSFORMERS_OFFLINE': '1', 'TOKENIZERS_PARALLELISM': 'false', 'OMP_NUM_THREADS': '4'}


def state(stage, **detail):
    value = {'utc': utc(), 'stage': stage, 'queue_pid': os.getpid(), **detail}
    write_json(QUEUE / 'state.json', value)
    with (QUEUE / 'events.jsonl').open('a') as f:
        f.write(json.dumps(value, ensure_ascii=False) + '\n')
    print(json.dumps(value, ensure_ascii=False), flush=True)


def main():
    lock = (QUEUE / 'queue.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if (QUEUE / 'events.jsonl').exists():
        raise ValueError('Queue already attempted; use a versioned recovery')
    plan = json.loads((QUEUE / 'plan.json').read_text())
    child = None
    state('STARTING', plan_sha256=sha(QUEUE / 'plan.json'))
    try:
        for phase in plan['phases']:
            for item in plan['frozen_files']:
                if sha(ROOT / item['path']) != item['sha256']:
                    raise ValueError('Queued file changed: ' + item['path'])
            while True:
                pressure = subprocess.check_output(['memory_pressure', '-Q'], text=True)
                match = re.search(r'memory free percentage:\s*(\d+)%', pressure)
                if match and int(match[1]) >= 30:
                    break
                state('WAITING_MEMORY', next_phase=phase['name'], memory_pressure=pressure.strip())
                time.sleep(30)
            with (QUEUE / (phase['name'] + '.log')).open('x') as log:
                child = subprocess.Popen(phase['command'], cwd=ROOT, env=ENV, stdout=log, stderr=subprocess.STDOUT)
                state('PROCESS_RUNNING', name=phase['name'], pid=child.pid, command=phase['command'])
                while child.poll() is None:
                    time.sleep(5)
            if child.returncode:
                raise RuntimeError(f"{phase['name']} failed with exit code {child.returncode}; preserve attempt")
            expected = ROOT / phase['completion_file']
            completed = json.loads(expected.read_text())
            if completed.get(phase['completion_key']) != phase['completion_value']:
                raise ValueError('Completion check failed: ' + phase['name'])
            state('PHASE_COMPLETE', name=phase['name'], completion_sha256=sha(expected))
        result = {'status': 'COMPUTE_COMPLETE_INDEPENDENT_AUDIT_AND_EXCEL_PENDING', 'utc': utc(),
                  'continuation_report': 'reports/sft-v2-rank16-epochs-20260924',
                  'rank32_report': 'reports/sft-v2-rank32-20260924',
                  'rank32_pairing': 'reports/sft-v2-rank32-vs-rank16-20260924',
                  'GRPO': 'AUTHORIZED_NEXT_DIRECTION_TECHNICAL_PROTOCOL_PENDING',
                  'test_challenge': 'NOT_USED'}
        write_json(QUEUE / 'result.json', result)
        state(result['status'])
    except BaseException as error:
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)
            try:
                child.wait(timeout=45)
            except subprocess.TimeoutExpired:
                child.terminate()
                child.wait(timeout=15)
        (QUEUE / 'failure.txt').write_text(traceback.format_exc())
        state('FAILED', error=type(error).__name__, message=str(error))
        write_json(QUEUE / 'result.json', {'status': 'FAILED', 'message': str(error)})
        raise


if __name__ == '__main__':
    main()
