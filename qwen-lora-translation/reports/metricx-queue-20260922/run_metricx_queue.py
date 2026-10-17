#!/usr/bin/env python3
"""Serial, recorded MetricX GRPO queue; each arm resets after its own smoke."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import runpy
import signal
import subprocess
import time
import traceback
from sft_support import sha, write_json

ROOT = Path(__file__).resolve().parents[1]
POLICY = '/home/researcher/venvs/mlx-vlm/bin/python'
PREPARE = runpy.run_path(str(ROOT.parent/'.project/scripts/new_run.py'))['prepare_run']
SOURCES = ('run_metricx_grpo.py','grpo_policy.py','grpo_precision.py','grpo_rewards.py',
           'metricx_rewards.py','metricx_reward_worker.py','grpo_client.py','run_valid_comparison.py',
           'run_ek2_sft.py','grpo_native_eval.py','sft_support.py')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--queue-dir', type=Path, required=True)
    args = parser.parse_args()
    queue = args.queue_dir.resolve()
    queue.mkdir(exist_ok=False)
    protocol = ROOT/'configs/grpo_20260922_v5_metricx.json'
    sources = {name:sha(ROOT/'scripts'/name) for name in SOURCES}
    gate = ROOT/'reports/metricx-reward-gate-20260922'
    if json.loads((gate/'result.json').read_text())['status'] != 'PASS':
        raise ValueError('Reward integration did not pass')
    for item in json.loads((gate/'manifest.json').read_text())['files']:
        if sha(gate/item['path']) != item['sha256']:
            raise ValueError('Reward gate evidence changed')
    jobs = []
    for arm in ('C','D','F'):
        smoke = f'2026-09-22_metricx_smoke_{arm.lower()}_01'
        jobs.extend([{'run':smoke,'arm':arm,'mode':'smoke'},
                     {'run':f'2026-09-22_metricx_grpo_{arm.lower()}_01','arm':arm,'mode':'train','smoke':smoke}])
    write_json(queue/'plan.json',{'created_utc':datetime.now(timezone.utc).isoformat(),
        'protocol':str(protocol.relative_to(ROOT)), 'protocol_sha256':sha(protocol), 'sources':sources,
        'jobs':jobs,'max_concurrent_gpu_jobs':1,'formal_groups_per_arm':1003,'test_generated':False})
    shutil_source = Path(__file__).read_bytes()
    (queue/Path(__file__).name).write_bytes(shutil_source)
    process = None
    states = {j['run']:'not_started' for j in jobs}

    def event(phase, **details):
        row={'utc':datetime.now(timezone.utc).isoformat(),'phase':phase,**details}
        with (queue/'events.jsonl').open('a') as stream:
            stream.write(json.dumps(row,ensure_ascii=False)+'\n')
        print(json.dumps(row,ensure_ascii=False),flush=True)

    def status(stage, active=None):
        current=json.loads((ROOT/'status.json').read_text())
        current.update(stage=stage,active_run='runs/'+active if active else None,
                       active_runs=['runs/'+active] if active else [])
        current['grpo'].update(execution_protocol=str(protocol.relative_to(ROOT)),
            queue=str(queue.relative_to(ROOT)),queue_states=states,training=stage,
            reward_quality_metric='MetricX-24-Hybrid-Large',
            checkpoint_selection='lowest mean validation MetricX, earliest tie')
        current['metricx_preflight']['formal_reward_adopted']=True
        write_json(ROOT/'status.json',current)
        write_json(queue/'state.json',{'utc':datetime.now(timezone.utc).isoformat(),'jobs':states,
                   'active':active,'stage':stage,'queue_pid':os.getpid(),'training_pid':process.pid if active and process else None})

    try:
        for job in jobs:
            if sha(protocol) != json.loads((queue/'plan.json').read_text())['protocol_sha256']:
                raise ValueError('Protocol changed while queue active')
            for name, digest in sources.items():
                if sha(ROOT/'scripts'/name) != digest:
                    raise ValueError('Training source changed while queue active: '+name)
            name=job['run']
            folder=PREPARE(ROOT.parent,'qwen-lora-translation',name,
                question=f"MetricX reward adaptation arm {job['arm']} {job['mode']}; all full candidates scored")
            command=[POLICY,'-u','scripts/run_metricx_grpo.py','--mode',job['mode'],'--arm',job['arm'],
                     '--config',str(protocol),'--run-dir',str(folder)]
            if 'smoke' in job:
                command += ['--smoke-run',str(ROOT/'runs'/job['smoke'])]
            with (folder/'logs/console.log').open('x') as log:
                process=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
                states[name]='running'
                status('METRICX_GRPO_'+job['mode'].upper()+'_RUNNING',name)
                event('started',run=name,pid=process.pid,mode=job['mode'])
                while process.poll() is None:
                    time.sleep(5)
                manifest=json.loads((folder/'run-manifest.json').read_text())
                states[name]=manifest['status']
                if process.returncode != 0 or states[name]!='complete':
                    raise RuntimeError(f'{name} exited {process.returncode}; manifest={states[name]}')
                result=json.loads((folder/'outputs/result.json').read_text())
                if result['status']!='PASS':
                    raise RuntimeError('Run ended without technical pass: '+name)
                event('completed',run=name,selected_step=result['selected_step'],
                      selected_valid_MetricX=result['selected_valid_MetricX'])
            process=None
        status('METRICX_GRPO_THREE_ARMS_TRAINED_ANALYSIS_PENDING')
        event('training_complete',arms=3)
        write_json(queue/'result.json',{'status':'TRAINING_COMPLETE','formal_runs':[j['run'] for j in jobs if j['mode']=='train'],
            'analysis_status':'PENDING','test_generated':False})
    except BaseException as error:
        if process and process.poll() is None:
            process.send_signal(signal.SIGINT)
            try:
                process.wait(timeout=45)
            except subprocess.TimeoutExpired:
                process.terminate();process.wait(timeout=15)
        for job in jobs:
            p=ROOT/'runs'/job['run']/'run-manifest.json'
            if p.exists(): states[job['run']]=json.loads(p.read_text())['status']
        status('METRICX_GRPO_QUEUE_INTERRUPTED' if isinstance(error,KeyboardInterrupt) else 'METRICX_GRPO_QUEUE_FAILED')
        (queue/'failure.txt').write_text(traceback.format_exc())
        write_json(queue/'result.json',{'status':'FAILED','error':type(error).__name__,'message':str(error)})
        event('failed',message=str(error))
        raise


if __name__=='__main__':
    main()
