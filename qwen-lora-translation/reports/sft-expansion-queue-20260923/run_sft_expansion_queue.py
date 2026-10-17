#!/usr/bin/env python3
"""After reserve scoring, curate and execute two recorded expanded-data SFT arms."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import signal
import subprocess
import time
import traceback
from sft_support import sha, write_json, utc

ROOT=Path(__file__).resolve().parents[1]
POLICY='/home/researcher/venvs/mlx-vlm/bin/python'
PREPARE=runpy.run_path(str(ROOT.parent/'.project/scripts/new_run.py'))['prepare_run']
SOURCES=('run_expanded_sft.py','prepare_expanded_sft.py','prepare_real_corpus.py','corpus_rules.py',
         'sft_support.py','run_ek2_sft.py','run_valid_comparison.py','analyze_expanded_sft.py',
         'analyze_sft_ablation.py','grpo_client.py','grpo_reward_worker.py','grpo_rewards.py')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--queue-dir',type=Path,required=True)
    args=parser.parse_args()
    queue=args.queue_dir.resolve();queue.mkdir(exist_ok=False)
    sources={name:sha(ROOT/'scripts'/name) for name in SOURCES}
    write_json(queue/'plan.json',{'utc':utc(),'sources':sources,'arms':['expanded_fresh','expanded_continue'],
        'purpose':'real reserve data expansion; same rank8, last16, scale20, lr5e-6',
        'concurrency':'one expansion training process; may overlap one GRPO process after CPU QE ends',
        'checkpoint_selection':'minimum validation loss among each 1000 steps and endpoint; earliest tie',
        'test_generated':False})
    (queue/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
    process=None

    def state(stage,**details):
        row={'utc':utc(),'stage':stage,'queue_pid':os.getpid(),**details}
        write_json(queue/'state.json',row)
        with (queue/'events.jsonl').open('a') as stream:stream.write(json.dumps(row,ensure_ascii=False)+'\n')
        print(json.dumps(row,ensure_ascii=False),flush=True)

    def verify_sources():
        for name,digest in sources.items():
            if sha(ROOT/'scripts'/name)!=digest:raise ValueError('Expansion source changed: '+name)

    def command(args,log_name):
        nonlocal process
        verify_sources()
        with (queue/log_name).open('x') as log:
            process=subprocess.Popen(args,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,
                env={**os.environ,'MLX_ENABLE_TF32':'1'})
            state('PROCESS_RUNNING',pid=process.pid,command=args,log=log_name)
            while process.poll() is None:time.sleep(5)
            if process.returncode:raise RuntimeError(f'Process failed ({process.returncode}): {log_name}')
            process=None

    try:
        state('WAITING_FOR_COMPLETE_RESERVE_QE')
        while not (ROOT/'reports/reserve-qe-20260922/result.json').exists():
            check=subprocess.run(['pgrep','-f','scripts/score_reserve_qe.py --output reports/reserve-qe-20260922'],capture_output=True)
            if check.returncode:raise RuntimeError('Reserve scorer exited without a complete result')
            time.sleep(30)
        verify_sources()
        package=ROOT/'data/prepared/ek2-expanded-sft-v1'
        command([POLICY,'-u','scripts/prepare_expanded_sft.py','--output',str(package)],'prepare.log')
        summary=json.loads((package/'summary.json').read_text())
        n=summary['train_total']
        reference_run=ROOT/'runs/2026-09-22_sft_lr5e6_01'
        reference=json.loads((reference_run/'outputs/result.json').read_text())
        base=json.loads((ROOT/'configs/grpo_20260922_v5_metricx.json').read_text())
        protocol={'version':'2026-09-23-expanded-real-sft-v1','status':'FROZEN_BEFORE_TRAINING',
            'model':base['model'],'base_sha256':base['base_sha256'],'dataset':str(package.relative_to(ROOT)),
            'dataset_manifest_sha256':sha(package/'manifest.json'),'train_count':n,
            'supervised_tokens':sum(r['tokens']['supervised'] for r in read_rows(package/'canonical/train_sft.jsonl')),
            'reference':{'run':str(reference_run.relative_to(ROOT)),'adapter':reference['selected_adapter'],
                         'adapter_sha256':sha(ROOT/reference['selected_adapter']/'adapters.safetensors')},
            'arms':{'expanded_fresh':{'rank':8,'learning_rate':5e-6,'initialization':'fresh_base'},
                    'expanded_continue':{'rank':8,'learning_rate':5e-6,'initialization':'continue_best_sft'}},
            'validation_steps':sorted(set(list(range(1000,n,1000))+[n])),
            'checkpoint_selection':'minimum reference-token-weighted validation loss over predeclared checkpoints; earliest tie',
            'selection_excludes_untrained_initializer':True,'epochs':1,'batch_size':1,'seed':42,
            'last_blocks':16,'lora_direct_scale':20,'dropout':0,'optimizer':'fresh Adam in both arms',
            'lr_schedule':'constant','gradient_clip_norm':1.0,'max_sequence_tokens':1024,'truncation':False,
            'same_prompt_and_validation':True,'new_data_are_original_project_translations':True,
            'limitations':['data size and gradient budget both differ from original 1006-example SFT',
                'continued arm repeats original samples and starts from a development-selected adapter',
                'QE selection is not certified semantic annotation','single seed; held-out test remains untouched']}
        path=ROOT/'configs/sft_expanded_20260923.json'
        with path.open('x') as stream:stream.write(json.dumps(protocol,ensure_ascii=False,indent=2)+'\n')
        write_json(queue/'frozen_protocol.json',protocol)
        state('EXPANDED_DATASET_READY',records=n,new_records=summary['new_reserve_selected'],threshold=summary['threshold'])
        runs=[]
        for arm in protocol['arms']:
            # Read current pressure, not accumulated swap usage. Leave the machine usable.
            pressure=subprocess.run(['memory_pressure','-Q'],capture_output=True,text=True,check=True).stdout
            match=re.search(r'memory free percentage:\s*(\d+)%',pressure)
            if not match or int(match[1])<25:
                state('WAITING_FOR_MEMORY_HEADROOM',memory_pressure=pressure.strip())
                while not match or int(match[1])<25:
                    time.sleep(30)
                    pressure=subprocess.run(['memory_pressure','-Q'],capture_output=True,text=True,check=True).stdout
                    match=re.search(r'memory free percentage:\s*(\d+)%',pressure)
            name=f'2026-09-23_sft_{arm}_01'
            folder=PREPARE(ROOT.parent,'qwen-lora-translation',name,question='Does screened real data expansion improve held-out project translation? '+arm)
            state('TRAINING_STARTING',run=name,arm=arm,records=n)
            command([POLICY,'-u','scripts/run_expanded_sft.py','--protocol',str(path),'--arm',arm,'--run-dir',str(folder)],arm+'.log')
            if json.loads((folder/'run-manifest.json').read_text())['status']!='complete':raise ValueError('Training did not complete')
            runs.append(folder)
            state('ANALYSIS_STARTING',run=name)
            report=ROOT/f'reports/sft-expanded-{arm}-20260923'
            command([str(ROOT/'.venv-eval/bin/python'),'-u','scripts/analyze_expanded_sft.py','--runs',str(folder),'--output',str(report)],arm+'-analysis.log')
            measured=json.loads((report/'summary.json').read_text())
            state('ARM_COMPLETE',run=name,metrics=measured['aggregate_metrics'],
                  both_validation_means_exceed_deepseek=measured['both_validation_means_exceed_deepseek'])
        state('COMPLETE',runs=[str(p.relative_to(ROOT)) for p in runs])
        write_json(queue/'result.json',{'status':'COMPLETE','runs':[str(p.relative_to(ROOT)) for p in runs],'test_generated':False})
    except BaseException as error:
        if process and process.poll() is None:
            process.send_signal(signal.SIGINT)
            try:process.wait(timeout=45)
            except subprocess.TimeoutExpired:process.terminate();process.wait(timeout=15)
        (queue/'failure.txt').write_text(traceback.format_exc())
        state('FAILED',error=type(error).__name__,message=str(error))
        write_json(queue/'result.json',{'status':'FAILED','message':str(error)})
        raise


def read_rows(path):
    with path.open() as stream:return [json.loads(line) for line in stream]


if __name__=='__main__':main()
