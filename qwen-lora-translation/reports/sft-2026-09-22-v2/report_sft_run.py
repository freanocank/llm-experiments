#!/usr/bin/env python3
"""Create a new article-ready summary and plots from a completed SFT run."""

import argparse
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    manifest=json.loads((args.run/'run-manifest.json').read_text())
    result=json.loads((args.run/'outputs/result.json').read_text())
    if manifest['status']!='complete' or result['mode']!='train' or result['status']!='PASS':
        raise ValueError('Only summarize a completed formal training run')
    experiment=args.run.resolve().parents[1]
    repository=experiment.parent
    for item in manifest['inputs']+manifest['outputs']:
        p=repository/item['path']
        if p.stat().st_size!=item['bytes'] or sha(p)!=item['sha256']:
            raise ValueError('Run artifact changed: '+item['path'])
    rows=[json.loads(line) for line in (args.run/'logs/train_steps.jsonl').open()]
    order=json.loads((args.run/'inputs/training_order.json').read_text())['ids']
    if [r['step'] for r in rows]!=list(range(1,1007)) or [r['segment_id'] for r in rows]!=order or len(set(order))!=1006:
        raise ValueError('Missing/repeated/out-of-order training records')
    if any(not math.isfinite(r[k]) for r in rows for k in ('loss','gradient_norm_before_clip','seconds')):
        raise ValueError('Nonfinite training measurement')
    validations=[json.loads(p.read_text()) for p in sorted((args.run/'outputs').glob('valid_step_*.json'))]
    if [v['step'] for v in validations]!=[0,250,500,750,1000,1006]:
        raise ValueError('Unexpected validation schedule')
    identities=None
    for v in validations:
        ids=[r['segment_id'] for r in v['rows']]
        if len(ids)!=200 or len(set(ids))!=200 or identities is not None and ids!=identities:
            raise ValueError('Validation samples differ')
        identities=ids
        recomputed=sum(r['loss']*r['target_tokens'] for r in v['rows'])/sum(r['target_tokens'] for r in v['rows'])
        if abs(recomputed-v['loss'])>1e-10:
            raise ValueError('Validation aggregation mismatch')
    chosen=min(validations[1:],key=lambda v:(v['loss'],v['step']))
    prelisted=min((v for v in validations if v['step'] in (250,500,750,1006)),key=lambda v:(v['loss'],v['step']))
    if chosen['step']!=result['selected_step']:
        raise ValueError('Checkpoint selection differs from declared rule')
    for c in result['checkpoints']:
        if sha(experiment/c['path']/'adapters.safetensors')!=c['sha256']:
            raise ValueError('Checkpoint changed: '+c['path'])
    if not result['base_weight_hash_unchanged'] or not result['reload_greedy_tokens_equal'] or abs(result['reload_loss_difference'])>1e-5:
        raise ValueError('Runtime verification did not pass')
    args.output.mkdir(exist_ok=False)
    epoch_seconds=sum(r['seconds'] for r in rows)
    summary={**result,'baseline_valid_loss_recomputed':validations[0]['loss'],
             'valid_loss_absolute_change':chosen['loss']-validations[0]['loss'],
             'valid_loss_relative_change_percent':100*(chosen['loss']/validations[0]['loss']-1),
             'valid_loss_by_step':[{'step':v['step'],'loss':v['loss']} for v in validations],
             'sum_update_seconds':epoch_seconds,'median_update_seconds':float(np.median([r['seconds'] for r in rows])),
             'max_update_seconds':max(r['seconds'] for r in rows),
             'train_complete_tokens_seen':sum(r['complete_tokens'] for r in rows),
             'gradient_clip_triggered_steps':sum(r['gradient_norm_before_clip']>1 for r in rows),
             'training_count_and_order_audit':'PASS_1006_UNIQUE_EXAMPLES_ONCE',
             'validation_aggregation_and_selection_audit':'PASS',
             'run_artifact_hash_audit':'PASS',
             'checkpoint_hash_audit':'PASS',
             'validation_schedule_deviation':{'prelisted_steps':[0,250,500,750,1006],'actual_steps':[v['step'] for v in validations],
                 'reason':'The frozen runner used step % 250 == 0 or final step, adding step 1000. Original configuration, code and outputs are preserved.',
                 'prelisted_schedule_selected_step':prelisted['step'],'selection_unchanged':prelisted['step']==chosen['step']},
             'process_wall_seconds':(datetime.fromisoformat(manifest['finished_utc'])-datetime.fromisoformat(manifest['started_utc'])).total_seconds(),
             'run_manifest_sha256':sha(args.run/'run-manifest.json'),
             'source_log_sha256':sha(args.run/'logs/train_steps.jsonl'),
             'closed_console_sha256':sha(args.run/'logs/console.log'),
             'interpretation':'Validation teacher-forced cross-entropy is development evidence, not COMET/BLEU or measured free-generation quality.'}
    write(args.output/'summary.json',summary)
    steps=np.array([r['step'] for r in rows]);loss=np.array([r['loss'] for r in rows])
    weights=np.array([r['supervised_tokens'] for r in rows]);window=50
    smooth=np.convolve(loss*weights,np.ones(window),'valid')/np.convolve(weights,np.ones(window),'valid')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
    fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
    axes[0].plot(steps,loss,color='#aeb7c1',alpha=.45,lw=.7,label='Individual example')
    axes[0].plot(steps[window-1:],smooth,color='#17646c',lw=2,label='50-step token-weighted mean')
    axes[0].set(title='SFT training loss',xlabel='Optimizer step',ylabel='Cross-entropy (nats / target token)')
    axes[0].legend(frameon=False,fontsize=8)
    axes[1].plot([v['step'] for v in validations],[v['loss'] for v in validations],color='#ba6130',marker='o',lw=2)
    axes[1].scatter([chosen['step']],[chosen['loss']],s=100,facecolors='none',edgecolors='#23394d',linewidths=2,label=f'Selected step {chosen["step"]}')
    axes[1].set(title='Validation: same 200 held-out records',xlabel='Optimizer step',ylabel='Token-weighted cross-entropy')
    axes[1].legend(frameon=False,fontsize=8)
    for ax in axes:ax.grid(alpha=.18);ax.set_xlim(-15,1040)
    axes[0].set_ylim(bottom=0)
    fig.suptitle('Qwen3.5-4B 4-bit · EK2 real corpus · LoRA rank 8 · one epoch',fontsize=12)
    fig.savefig(args.output/'loss_curves.png',dpi=180)
    fig.savefig(args.output/'loss_curves.svg')
    plt.close(fig)
    artifact=[]
    for p in sorted((experiment/'adapters'/manifest['run_id']).rglob('*')):
        if p.is_file():artifact.append({'path':p.relative_to(experiment).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)})
    write(args.output/'adapter_artifacts.json',artifact)
    shutil.copyfile(__file__,args.output/'report_sft_run.py')
    write(args.output/'report_provenance.json',{'command':sys.argv,'python_version':sys.version,
          'matplotlib':matplotlib.__version__,'numpy':np.__version__,
          'source_sha256':sha(Path(__file__)),'model_calls':0,'training_environment_modified':False,
          'generation_probe_settings':{'scope':'one training record only; technical reload check','decoding':'argmax','max_new_tokens':64,'eos_token_ids':[248044,248046],'thinking':False}})
    print(json.dumps({k:summary[k] for k in ['selected_step','baseline_valid_loss','selected_valid_loss','valid_loss_relative_change_percent','sum_update_seconds','peak_metal_gb']},indent=2))


if __name__=='__main__':main()
