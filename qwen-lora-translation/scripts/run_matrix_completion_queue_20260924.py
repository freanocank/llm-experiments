#!/usr/bin/env python3
"""Finish the existing development matrix, then the interrupted rank16 arm."""
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time
import traceback
from sft_support import read_jsonl, sha, utc, write_json

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT/'reports/matrix-completion-queue-20260924'
RUN = ROOT/'runs/2026-09-24_shared_assets_valid_01'
RESUME = ROOT/'runs/2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01'
POLICY = '/home/researcher/venvs/mlx-vlm/bin/python'
EVAL = str(ROOT/'.venv-eval/bin/python')
ENV = {**os.environ, 'MLX_ENABLE_TF32': '1', 'HF_HUB_OFFLINE': '1',
       'TRANSFORMERS_OFFLINE': '1', 'TOKENIZERS_PARALLELISM': 'false', 'OMP_NUM_THREADS': '4'}
children = []


def state(stage, **details):
    value = {'utc': utc(), 'stage': stage, 'queue_pid': os.getpid(), **details}
    write_json(QUEUE/'state.json', value)
    with (QUEUE/'events.jsonl').open('a') as f:
        f.write(json.dumps(value, ensure_ascii=False)+'\n')
    print(json.dumps(value, ensure_ascii=False), flush=True)


def launch(command, name):
    with (QUEUE/(name+'.log')).open('x') as log:
        process = subprocess.Popen(command, cwd=ROOT, env=ENV, stdout=log, stderr=subprocess.STDOUT)
    children.append(process)
    state('PROCESS_LAUNCHED', name=name, pid=process.pid, command=command)
    return process


def wait_for(process, name):
    while process.poll() is None:
        time.sleep(5)
    if process.returncode:
        raise RuntimeError(f'{name} exited with code {process.returncode}; inspect preserved log')


def gpu_headroom():
    while True:
        pressure = subprocess.check_output(['memory_pressure', '-Q'], text=True)
        match = re.search(r'memory free percentage:\s*(\d+)%', pressure)
        if match and int(match[1]) >= 30:
            return
        state('WAITING_MEMORY', memory_pressure=pressure.strip())
        time.sleep(30)


def command(args, name):
    gpu_headroom()
    wait_for(launch(args, name), name)


def main():
    lock = (QUEUE/'queue.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if (QUEUE/'events.jsonl').exists():
        raise ValueError('Queue already attempted; create a versioned recovery, never relaunch blindly')
    code_names = ('run_matrix_completion_queue_20260924.py', 'resume_rank16_20260924.py',
                  'run_expanded_sft_depth32_v2.py', 'analyze_expanded_sft.py',
                  'compare_expanded_candidate.py')
    sources = {name: sha(ROOT/'scripts'/name) for name in code_names}
    write_json(QUEUE/'plan.json', {'utc': utc(), 'script_sha256': sources,
        'matrix_run': str(RUN.relative_to(ROOT)), 'matrix_freeze_sha256': sha(RUN/'inputs/freeze.json'),
        'resume_run': str(RESUME.relative_to(ROOT)),
        'resume_plan_sha256': sha(ROOT/'configs/resume_rank16_20260924.json'),
        'gpu_execution': 'serial local generation, then COMET scoring, then rank16 resume, then COMET scoring',
        'API_execution': 'one paired E0/E1 200-row development batch, independent of local GPU',
        'test_challenge': 'NOT_USED', 'workbook': 'pending verified append after scored results'})
    for name in code_names:
        (QUEUE/name).write_bytes((ROOT/'scripts'/name).read_bytes())
    state('STARTING')
    try:
        manifest = json.loads((RUN/'run-manifest.json').read_text())
        manifest.update(status='running', started_utc=utc(), queue_pid=os.getpid())
        write_json(RUN/'run-manifest.json', manifest)
        api = launch([POLICY, '-u', 'scripts/run_final_deepseek.py', '--run-dir', str(RUN)], 'paired_deepseek')
        for arm in 'ABCDF':
            state('LOCAL_GENERATION_STARTING', arm=arm)
            command([POLICY, '-u', 'scripts/run_development_local_20260924.py',
                     '--run-dir', str(RUN), '--arm', arm], 'local_'+arm)
            complete = json.loads((RUN/f'outputs/{arm}.completion.json').read_text())
            if complete['status'] != 'COMPLETE':
                raise ValueError('Local completion missing: '+arm)
            state('LOCAL_GENERATION_COMPLETE', arm=arm)
        wait_for(api, 'paired_deepseek')
        for cell in [a+str(c) for a in 'ABCDEF' for c in (0,1)]:
            rows = read_jsonl(RUN/f'outputs/{cell}.local.jsonl')
            if len(rows) != 200 or any(r['status'] != 'ok' or not r['raw_text'].strip() for r in rows):
                raise ValueError('Incomplete cell must be resolved: '+cell)
        state('MATRIX_SCORING_STARTING')
        report = ROOT/'reports/shared-assets-valid-20260924'
        command([EVAL, '-u', 'scripts/analyze_development_matrix_20260924.py',
                 '--run-dir', str(RUN), '--output', str(report)], 'matrix_analysis')
        manifest.update(status='complete', finished_utc=utc(), report=str(report.relative_to(ROOT)))
        write_json(RUN/'run-manifest.json', manifest)
        state('MATRIX_SCORED', report=str(report.relative_to(ROOT)))
        for name, digest in sources.items():
            if sha(ROOT/'scripts'/name) != digest:
                raise ValueError('Queued source changed: '+name)
        state('RANK16_RESUME_STARTING')
        command([POLICY, '-u', 'scripts/resume_rank16_20260924.py',
                 '--protocol', str(ROOT/'configs/sft_expanded_depth32_lore_ui_rank16_20260923.json'),
                 '--arm', 'expanded_depth32_lore_ui_rank16', '--run-dir', str(RESUME)], 'rank16_resume')
        if json.loads((RESUME/'run-manifest.json').read_text())['status'] != 'complete':
            raise ValueError('Resumed training incomplete')
        candidate = ROOT/'reports/sft-v2-rank16-resumed-20260924'
        state('RANK16_SCORING_STARTING')
        command([EVAL, '-u', 'scripts/analyze_expanded_sft.py', '--runs', str(RESUME),
                 '--output', str(candidate)], 'rank16_analysis')
        command([EVAL, '-u', 'scripts/compare_expanded_candidate.py',
                 '--control-report', str(ROOT/'reports/sft-expanded-expanded_depth32_lore_ui-20260923'),
                 '--candidate-report', str(candidate), '--changed-field', 'rank',
                 '--output', str(ROOT/'reports/sft-v2-rank16-vs-rank8-20260924')], 'rank16_pairing')
        state('COMPUTE_COMPLETE_ARCHIVE_PENDING')
        write_json(QUEUE/'result.json', {'status': 'COMPUTE_COMPLETE_ARCHIVE_PENDING',
            'matrix_report': str(report.relative_to(ROOT)), 'rank16_report': str(candidate.relative_to(ROOT)),
            'final_test_challenge': 'NOT_USED', 'workbook': 'PENDING_VERIFIED_APPEND'})
    except BaseException as error:
        # Interrupt only processes this queue launched; preserve checkpoint/log files.
        for child in children:
            if child.poll() is None:
                child.send_signal(signal.SIGINT)
                try:
                    child.wait(timeout=45)
                except subprocess.TimeoutExpired:
                    child.terminate()
                    child.wait(timeout=15)
        (QUEUE/'failure.txt').write_text(traceback.format_exc())
        state('FAILED', error=type(error).__name__, message=str(error))
        write_json(QUEUE/'result.json', {'status': 'FAILED', 'message': str(error)})
        raise


if __name__ == '__main__':
    main()
