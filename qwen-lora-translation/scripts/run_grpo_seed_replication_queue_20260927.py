#!/usr/bin/env python3
"""One finite sequential experiment; no scheduled task or polling monitor."""
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import traceback

from sft_support import sha, utc, write_json

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / 'reports/grpo-half-lr-replication-queue-20260927'


def state(stage, **details):
    row = {'utc':utc(),'stage':stage,'queue_pid':os.getpid(),**details}
    write_json(QUEUE/'state.json',row)
    with (QUEUE/'events.jsonl').open('a') as stream:
        stream.write(json.dumps(row,ensure_ascii=False)+'\n')
    print(json.dumps(row,ensure_ascii=False),flush=True)


def interrupted(signum, frame):
    raise KeyboardInterrupt('Queue received signal '+str(signum))


def main():
    lock = (QUEUE/'queue.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if (QUEUE/'events.jsonl').exists():
        raise ValueError('Attempt already started; preserve it and create another version')
    plan = json.loads((QUEUE/'plan.json').read_text())
    child = None
    try:
        for phase in plan['phases']:
            for item in plan['frozen_files']:
                if sha(ROOT/item['path']) != item['sha256']:
                    raise ValueError('Frozen input changed: '+item['path'])
            for item in plan['prerequisites']:
                source = ROOT/item['path']
                if sha(source) != item['sha256'] or json.loads(source.read_text()).get(item['key']) != item['value']:
                    raise ValueError('Prerequisite failed or changed: '+item['path'])
            pressure = subprocess.check_output(['memory_pressure','-Q'],text=True)
            match = re.search(r'memory free percentage:\s*(\d+)%',pressure)
            if not match or int(match[1]) < 30:
                raise RuntimeError('Insufficient memory before phase; no polling/retry: '+pressure.strip())
            env = {**os.environ,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1',
                   'TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'4',
                   'MLX_ENABLE_TF32':'0' if phase.get('policy_training') else '1'}
            with (QUEUE/(phase['name']+'.log')).open('x') as log:
                child = subprocess.Popen(phase['command'],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
                state('PROCESS_RUNNING',name=phase['name'],pid=child.pid,command=phase['command'])
                code = child.wait()
            if code:
                raise RuntimeError(phase['name']+' exited with code '+str(code))
            completion = ROOT/phase['completion_file']
            if json.loads(completion.read_text()).get(phase['completion_key']) != phase['completion_value']:
                raise ValueError('Completion metadata mismatch: '+phase['name'])
            state('PHASE_COMPLETE',name=phase['name'],completion_sha256=sha(completion))
        result = {'status':'COMPUTE_AND_AUDIT_COMPLETE_ARCHIVE_PENDING','utc':utc(),
                  'report':plan['report'],'recurring_monitor':False,'test_challenge':'NOT_USED'}
        write_json(QUEUE/'result.json',result)
        state(result['status'])
    except BaseException as error:
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)
            try:
                child.wait(timeout=45)
            except subprocess.TimeoutExpired:
                child.terminate()
                child.wait(timeout=15)
        (QUEUE/'failure.txt').write_text(traceback.format_exc())
        write_json(QUEUE/'result.json',{'status':'FAILED','utc':utc(),'message':str(error)})
        state('FAILED',message=str(error))
        raise


if __name__ == '__main__':
    signal.signal(signal.SIGTERM,interrupted)
    signal.signal(signal.SIGHUP,interrupted)
    main()
