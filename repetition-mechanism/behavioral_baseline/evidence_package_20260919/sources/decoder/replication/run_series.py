from __future__ import annotations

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
    variants = json.loads((OUT/'frozen/variants.json').read_text())
    started = time.time()
    stages = []

    def status(state, **extra):
        _save(OUT/'queue.status.json', dict(status=state, pid=os.getpid(), stages=stages,
            expected_stages=2*len(variants), updated_utc=datetime.now(timezone.utc).isoformat(),
            elapsed_seconds=round(time.time()-started,1), **extra))

    for variant in variants:
        tag = variant['tag']
        target = OUT/'runs'/tag
        target.mkdir(parents=True,exist_ok=True)
        for stage in ['observations','patches']:
            output = target/f'{stage}.jsonl'
            dataset = OUT/'frozen'/f'{tag}{".patches" if stage=="patches" else ""}.jsonl'
            args = [str(ROOT/'.venv/bin/python'),str(OUT/'code/run.py'),
                    '--dataset',str(dataset),'--output',str(output),'--model',variant['model_path'],
                    '--block',str(variant['block']),'--vectors',str(target/'vectors'),'--checks']
            if stage=='observations':
                args += ['--profile-layers','--score-candidates']
            else:
                args += ['--baseline',str(target/'observations.jsonl')]
            status('running',current_variant=tag,current_stage=stage)
            _save(target/f'{stage}.launch.json', dict(args=args,started_utc=datetime.now(timezone.utc).isoformat()))
            with (target/f'{stage}.log').open('a') as log:
                process = subprocess.Popen(args,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
                _save(target/f'{stage}.launch.json',dict(args=args,pid=process.pid,started_utc=datetime.now(timezone.utc).isoformat()))
                result = process.wait()
            artifact_status = json.loads(output.with_suffix('.status.json').read_text()) if output.with_suffix('.status.json').exists() else {}
            stages.append(dict(variant=tag,stage=stage,returncode=result,artifact_status=artifact_status))
            if result or artifact_status.get('status')!='complete':
                status('failed',failed_variant=tag,failed_stage=stage)
                raise SystemExit(result or 1)
    status('complete')


if __name__=='__main__':
    main()
