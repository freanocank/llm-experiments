#!/usr/bin/env python3
"""Export timestamped research figures from complete recorded training steps."""
import argparse
import json
from pathlib import Path
import shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sft_support import sha, utc, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(exist_ok=False)
    raw=(args.run/'logs/train_steps.jsonl').read_bytes()
    complete=raw[:raw.rfind(b'\n')+1]
    rows=[json.loads(line) for line in complete.splitlines()]
    if not rows or [r['step'] for r in rows]!=list(range(1,len(rows)+1)):
        raise ValueError('Noncontiguous logged steps')
    (output/'train_steps_snapshot.jsonl').write_bytes(complete)
    manifest=json.loads((args.run/'run-manifest.json').read_text())
    result=json.loads((args.run/'outputs/result.json').read_text())
    if manifest['status']!='complete' or len(rows)!=1003 or result['groups']!=1003:
        raise ValueError('Final chart requires all 1003 completed source groups')
    x=np.array([r['step'] for r in rows])
    color='#246A9C'; secondary='#CA8A2D'
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
                         'axes.spines.right':False,'axes.labelcolor':'#26313D','text.color':'#26313D'})
    fig,axes=plt.subplots(3,2,figsize=(13,10))
    panels=axes.ravel()

    def values(key):return np.array([r[key] for r in rows],dtype=float)
    def series(ax,key,label=None):
        y=values(key)
        ax.plot(x,y,color=color,alpha=.28,linewidth=.9,label='Per source group' if not label else label)
        average=np.array([y[max(0,i-19):i+1].mean() for i in range(len(y))])
        ax.plot(x,average,color=color,linewidth=1.8,label='Trailing 20-group mean')
        ax.legend(frameon=False,fontsize=8)

    series(panels[0],'mean_reward')
    panels[0].set(title='Training reward',ylabel='Weighted reward')
    series(panels[1],'mean_metricx_raw')
    panels[1].set(title='Training MetricX error score',ylabel='MetricX (lower is better)')
    panels[1].set_ylim(bottom=0)
    panels[2].plot(x,values('gradient_norm_before_clip'),color=color,linewidth=1)
    panels[2].axhline(1,color='#535D66',linestyle='--',linewidth=1,label='Clip threshold = 1')
    panels[2].set(title='Gradient before clipping',ylabel='L2 norm',ylim=(0,None))
    panels[2].legend(frameon=False,fontsize=8)
    probability_difference=values('max_logp_difference')
    # Formal zero-advantage groups perform no gradient/parity pass. Their log
    # placeholder zero is missing evidence, not an unusually accurate check.
    probability_difference[probability_difference==0]=np.nan
    panels[3].plot(x,probability_difference,color=color,linewidth=1)
    panels[3].axhline(.05,color='#535D66',linestyle='--',linewidth=1,label='Gate = 0.05')
    panels[3].set(title='Sampling / training consistency (updates only)',ylabel='Max absolute log-probability difference',yscale='log')
    panels[3].legend(frameon=False,fontsize=8)
    series(panels[4],'seconds')
    panels[4].set(title='Time per source group',ylabel='Seconds',ylim=(0,None))
    panels[5].plot(x,values('active_metal_gb'),color=color,label='Active Metal allocation')
    panels[5].plot(x,values('peak_metal_gb'),color=secondary,linestyle='--',label='Process peak Metal allocation')
    panels[5].set(title='Training process memory',ylabel='GB (decimal)',ylim=(0,None))
    panels[5].legend(frameon=False,fontsize=8)
    for ax in panels:
        ax.set_xlabel('Training source-group index')
        ax.set_xlim(1,max(2,len(rows)))
        ax.grid(axis='y',alpha=.18)
    arm=json.loads((args.run/'inputs/config.json').read_text())['arm']
    fig.suptitle(f'MetricX GRPO arm {arm} — completed training through group {len(rows)}',fontsize=16,y=.98)
    fig.text(.07,.015,'Changing training examples; reward curves are not held-out translation quality. Memory excludes the separate metric worker.\n'
             f"{utc()} | {args.run.name} | {rows[-1]['optimizer_updates']} optimizer updates; {rows[-1]['zero_variance_groups']} zero-variance groups.",fontsize=9,color='#535D66')
    fig.tight_layout(rect=(.02,.06,.99,.955),h_pad=2,w_pad=3)
    fig.savefig(output/'training-progress.png',dpi=170)
    fig.savefig(output/'training-progress.svg')
    plt.close(fig)
    shutil.copyfile(__file__,output/'plot_metricx_complete_20260924.py')
    write_json(output/'manifest.json',{'utc':utc(),'scope':'COMPLETE_TRAINING_SNAPSHOT_NOT_TRANSLATION_QUALITY',
        'source_run':str(args.run.resolve()),'steps':len(rows),'update_count':rows[-1]['optimizer_updates'],
        'files':[{'path':p.name,'sha256':sha(p)} for p in sorted(output.iterdir()) if p.is_file()]})
    print(json.dumps({'output':str(output),'steps':len(rows)}),flush=True)


if __name__=='__main__':
    main()
