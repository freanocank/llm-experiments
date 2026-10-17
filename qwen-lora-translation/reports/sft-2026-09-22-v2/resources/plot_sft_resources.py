#!/usr/bin/env python3
"""Export recorded SFT diagnostics to CSV and scientific figures, without models."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    manifest=json.loads((args.run/'run-manifest.json').read_text())
    if manifest['status']!='complete':raise ValueError('Require completed run')
    rows=[json.loads(s) for s in (args.run/'logs/train_steps.jsonl').open()]
    assert len(rows)==1006 and [r['step'] for r in rows]==list(range(1,1007))
    events=[json.loads(s) for s in (args.run/'logs/events.jsonl').open()]
    args.output.mkdir(exist_ok=False)
    with (args.output/'training_steps.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    valid=[{'step':e['step'],'loss':e['loss']} for e in events if e['phase']=='validation']
    with (args.output/'validation_points.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['step','loss']);writer.writeheader();writer.writerows(valid)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
    x=np.array([r['step'] for r in rows]);fig,axes=plt.subplots(2,3,figsize=(14,7),layout='constrained')
    ax=axes[0,0];ax.plot(x,[r['loss'] for r in rows],lw=.65,color='#17646c');ax.set(title='Per-example training loss',ylabel='Cross-entropy / target token',ylim=(0,None))
    ax=axes[0,1];ax.plot(x,[r['gradient_norm_before_clip'] for r in rows],lw=.65,color='#936043');ax.axhline(1,color='#23394d',ls='--',label='Clip threshold = 1');ax.set(title='Gradient norm before clipping',ylabel='L2 norm',yscale='log');ax.legend(frameon=False,fontsize=8)
    ax=axes[0,2];seconds=np.array([r['seconds'] for r in rows]);ax.plot(x,seconds,lw=.65,color='#a7b4be',label='One update');ax.plot(x[49:],np.convolve(seconds,np.ones(50)/50,'valid'),color='#17646c',label='50-step mean');ax.set(title='Optimizer update duration',ylabel='Seconds',ylim=(0,None));ax.legend(frameon=False,fontsize=8)
    ax=axes[1,0];ax.plot(x,[r['active_metal_gb'] for r in rows],label='Active allocation');ax.plot(x,[r['peak_metal_gb'] for r in rows],label='Peak so far');ax.set(title='MLX Metal memory',ylabel='Decimal GB (not whole-system RAM)',ylim=(0,12));ax.legend(frameon=False,fontsize=8)
    ax=axes[1,1];ax.plot(x,[r['complete_tokens'] for r in rows],lw=.65,label='Prompt + target');ax.plot(x,[r['supervised_tokens'] for r in rows],lw=.65,label='Supervised suffix');ax.set(title='Tokens in each training record',ylabel='Tokens',ylim=(0,None));ax.legend(frameon=False,fontsize=8)
    ax=axes[1,2];ax.plot(x,np.cumsum(seconds),label='Sum of update durations');training=[e for e in events if e['phase']=='training'];ax.plot([e['step'] for e in training],[e['elapsed_training_seconds'] for e in training],label='Elapsed since updates began');ax.set(title='Cumulative training time',ylabel='Seconds (validation gaps included in elapsed)',ylim=(0,None));ax.legend(frameon=False,fontsize=8)
    for ax in axes.flat:ax.set_xlabel('Optimizer step');ax.set_xlim(-15,1040);ax.grid(alpha=.18)
    fig.suptitle('Recorded SFT diagnostics · 1,006 real examples · one epoch',fontsize=15)
    fig.savefig(args.output/'training_diagnostics.png',dpi=180);fig.savefig(args.output/'training_diagnostics.svg');plt.close(fig)
    shutil.copyfile(__file__,args.output/'plot_sft_resources.py')
    metadata={'source_run':str(args.run),'source_log_sha256':hashlib.sha256((args.run/'logs/train_steps.jsonl').read_bytes()).hexdigest(),'matplotlib':matplotlib.__version__,'numpy':np.__version__,'energy_measurement':'NOT_RECORDED; no energy-efficiency claim','notes':['Original raw logs unchanged.','Validation used full 200 records at every point.','Metal allocation is not whole-system physical RAM. Other local processes were running.','Training rows differ in content/length, so adjacent step loss is not a fixed-item evaluation.']}
    (args.output/'provenance.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'records':len(rows),'validation_points':len(valid),'output':str(args.output)}))

if __name__=='__main__':main()
