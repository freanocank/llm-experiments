from __future__ import annotations

import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from _run_guard import _save


def main():
    lock = (OUT/'queue.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    checks = json.loads((OUT/'technical_v1/checks.json').read_text())
    identity = json.loads((OUT/'technical_v1/identity.json').read_text())
    assert checks['status'] == 'passed', 'Technical checks not passed'
    assert identity['code_sha256'] == {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((OUT/'code').glob('*.py'))}, 'Code changed after technical verification'
    design = json.loads((OUT/'frozen/design.json').read_text())
    for rel, value in design['source_sha256'].items():
        assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest() == value, f'Source changed: {rel}'
    for rel, value in identity['frozen_integrity'].items():
        assert hashlib.sha256((OUT/rel).read_bytes()).hexdigest() == value, f'Frozen input changed: {rel}'
    target = OUT/'runs/qwen7b_base_plain'
    target.mkdir(parents=True,exist_ok=True)
    stages = []
    started = time.time()

    def status(state, **extra):
        _save(OUT/'queue.status.json',dict(status=state,pid=os.getpid(),stages=stages,expected_stages=2,expected_observations=80,expected_patches=960,updated_utc=datetime.now(timezone.utc).isoformat(),elapsed_seconds=round(time.time()-started,1),**extra))

    for stage in ['observations','patches']:
        output = target/f'{stage}.jsonl'
        args = [str(ROOT/'.venv/bin/python'),str(OUT/'code/run.py'),'--dataset',str(OUT/'frozen'/f'{stage}.jsonl'),'--output',str(output),'--model',design['model']['model_path'],'--block','25','--vectors',str(target/'vectors'),'--checks']
        if stage == 'observations':
            args += ['--profile-layers']
        else:
            args += ['--baseline',str(target/'observations.jsonl')]
        status('running',current_stage=stage)
        with (target/f'{stage}.log').open('a') as log:
            process = subprocess.Popen(args,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
            _save(target/f'{stage}.launch.json',dict(args=args,pid=process.pid,started_utc=datetime.now(timezone.utc).isoformat()))
            code = process.wait()
        state = json.loads(output.with_suffix('.status.json').read_text()) if output.with_suffix('.status.json').exists() else {}
        stages.append(dict(stage=stage,returncode=code,artifact_status=state))
        if code or state.get('status') != 'complete':
            status('failed',failed_stage=stage)
            raise SystemExit(code or 1)
    status('complete')


if __name__ == '__main__':
    main()
