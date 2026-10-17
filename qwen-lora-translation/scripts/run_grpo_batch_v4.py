#!/usr/bin/env python3
"""Bounded local GRPO queue: gates, two GPU jobs, three formal arms, analysis."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import runpy
import signal
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
POLICY = '/home/researcher/venvs/mlx-vlm/bin/python'
PREPARE = runpy.run_path(str(ROOT.parent/'.project/scripts/new_run.py'))['prepare_run']


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def state(run):
    p = ROOT/'runs'/run/'run-manifest.json'
    return json.loads(p.read_text())['status'] if p.exists() else 'not_prepared'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--queue-dir', type=Path, required=True)
    args = parser.parse_args()
    queue = args.queue_dir.resolve()
    queue.mkdir(exist_ok=False)
    # Final-test tooling is independent and can be prepared while training runs.
    final_prefixes = ('final_', 'prepare_final_', 'run_final_', 'analyze_final_', 'check_final_')
    sources = {p.name: sha(p) for p in (ROOT/'scripts').glob('*.py')
               if not p.name.startswith(final_prefixes)}
    write(queue/'plan.json', {'created_utc': datetime.now(timezone.utc).isoformat(),
        'max_concurrent_gpu_jobs': 2, 'sources': sources, 'formal_groups_per_arm': 1003,
        'final_test_generated': False, 'protocol': 'configs/grpo_20260922_v4.json'})
    jobs = [
        {'name':'2026-09-22_grpo_overflow_audit_01','existing':True,'phase':'gate'},
        {'name':'2026-09-22_grpo_smoke_c_04', 'phase':'gate', 'args':['scripts/run_ek2_grpo.py','--mode','smoke','--arm','C']},
        {'name':'2026-09-22_grpo_smoke_d_03', 'phase':'gate', 'args':['scripts/run_ek2_grpo.py','--mode','smoke','--arm','D']},
        {'name':'2026-09-22_grpo_smoke_f_03', 'phase':'gate', 'args':['scripts/run_ek2_grpo.py','--mode','smoke','--arm','F']},
        {'name':'2026-09-22_grpo_native_eval_audit_01','phase':'gate','args':['scripts/check_grpo_native_evaluation.py']},
        {'name':'2026-09-22_grpo_c_03','phase':'formal','args':['scripts/run_ek2_grpo.py','--mode','train','--arm','C','--smoke-run','runs/2026-09-22_grpo_smoke_c_04']},
        {'name':'2026-09-22_grpo_d_03','phase':'formal','args':['scripts/run_ek2_grpo.py','--mode','train','--arm','D','--smoke-run','runs/2026-09-22_grpo_smoke_d_03']},
        {'name':'2026-09-22_grpo_f_01','phase':'formal','args':['scripts/run_ek2_grpo.py','--mode','train','--arm','F','--smoke-run','runs/2026-09-22_grpo_smoke_f_03']},
    ]
    processes, streams = {}, {}

    def event(phase, **values):
        row = {'utc':datetime.now(timezone.utc).isoformat(),'phase':phase,**values}
        with (queue/'events.jsonl').open('a') as out:
            out.write(json.dumps(row,ensure_ascii=False)+'\n')
        print(json.dumps(row,ensure_ascii=False),flush=True)

    def verify_sources():
        for name, digest in sources.items():
            if sha(ROOT/'scripts'/name) != digest:
                raise ValueError('A Python source changed during the queue: '+name)

    try:
        while True:
            states = {j['name']:state(j['name']) for j in jobs}
            for name, process in processes.items():
                code = process.poll()
                if code is not None and (code != 0 or states[name] != 'complete'):
                    raise RuntimeError(f'{name} exited {code}, manifest {states[name]}')
            failures = {name:s for name,s in states.items() if s in ('failed','interrupted')}
            if failures:
                raise RuntimeError('A required gate or training failed: '+str(failures))
            active = [name for name,s in states.items() if s=='running']
            gates_done = all(states[j['name']]=='complete' for j in jobs if j['phase']=='gate')
            if gates_done:
                for j in jobs:
                    if j['phase']=='gate':
                        result = json.loads((ROOT/'runs'/j['name']/'outputs/result.json').read_text())
                        if result['status'] != 'PASS':
                            raise ValueError('A completed gate did not pass: '+j['name'])
            for job in jobs:
                if len(active)>=2:
                    break
                if states[job['name']]!='not_prepared' or (job['phase']=='formal' and not gates_done):
                    continue
                if job.get('existing'):
                    raise ValueError('Expected existing smoke is missing')
                verify_sources()
                name = job['name']
                folder = PREPARE(ROOT.parent,'qwen-lora-translation',name,
                    question='Recorded '+job['phase']+' stage in the full-FP32 GRPO queue')
                stream = (folder/'logs/console.log').open('w')
                command = [POLICY,'-u',*job['args'],'--run-dir',str(folder)]
                processes[name] = subprocess.Popen(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
                streams[name] = stream
                active.append(name)
                event('started',run=name,pid=processes[name].pid,stage=job['phase'])
            p = ROOT/'status.json'
            current = json.loads(p.read_text())
            current['active_runs'] = ['runs/'+name for name in active]
            current['active_run'] = current['active_runs'][0] if active else None
            current['stage'] = 'GRPO_FORMAL_TRAINING' if gates_done else 'GRPO_FULL_FP32_GATES'
            current['grpo']['queue'] = str(queue.relative_to(ROOT))
            current['grpo']['queue_states'] = states
            current['grpo']['training'] = 'V4_FORMAL_RUNNING' if gates_done else 'V4_GATES_IN_PROGRESS'
            write(p,current)
            write(queue/'state.json',{'utc':datetime.now(timezone.utc).isoformat(),'jobs':states,'active':active})
            if all(states[j['name']]=='complete' for j in jobs):
                break
            time.sleep(5)
        verify_sources()
        report = ROOT/'reports/grpo-2026-09-22-v4'
        command = [str(ROOT/'.venv-eval/bin/python'),'scripts/analyze_grpo.py','--runs',
            *['runs/'+j['name'] for j in jobs if j['phase']=='formal'],'--output',str(report)]
        event('analysis_started',report=str(report.relative_to(ROOT)))
        with (queue/'analysis.log').open('w') as log:
            subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
        current = json.loads((ROOT/'status.json').read_text())
        current['stage'] = 'GRPO_TRAINING_AND_VALIDATION_ANALYSIS_COMPLETE'
        current['grpo'].update(training='THREE_V4_FORMAL_ARMS_COMPLETE',report=str(report.relative_to(ROOT)),runtime_compatibility='ALL_V4_GATES_AND_FORMAL_RUNS_PASS')
        current['active_runs']=[];current['active_run']=None
        write(ROOT/'status.json',current)
        event('complete',formal_arms=3,validation_rows_per_arm=200,final_test_generated=False)
        write(queue/'result.json',{'status':'COMPLETE','report':str(report.relative_to(ROOT))})
    except BaseException as error:
        event('failed',error=type(error).__name__,message=str(error))
        (queue/'failure.txt').write_text(traceback.format_exc())
        for process in processes.values():
            if process.poll() is None:
                process.send_signal(signal.SIGINT)
        for process in processes.values():
            if process.poll() is None:
                try:
                    process.wait(timeout=25)
                except subprocess.TimeoutExpired:
                    process.terminate()
        states = {j['name']:state(j['name']) for j in jobs}
        write(queue/'state.json',{'utc':datetime.now(timezone.utc).isoformat(),'jobs':states,
            'active':[],'queue_status':'FAILED'})
        current = json.loads((ROOT/'status.json').read_text())
        current.update(stage='GRPO_QUEUE_FAILED',active_runs=[],active_run=None)
        current['grpo']['training']='V4_QUEUE_FAILED'
        current['grpo']['queue_states']=states
        write(ROOT/'status.json',current)
        write(queue/'result.json',{'status':'FAILED','message':str(error)})
        raise
    finally:
        for stream in streams.values():
            stream.close()


if __name__ == '__main__':
    main()
