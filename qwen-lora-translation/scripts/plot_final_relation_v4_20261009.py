import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
R=Path(__file__).resolve().parents[1];Q=R/'reports/final-relation-sft-evaluation-v2-20261009'
read=lambda p:json.loads(p.read_text())
def main():
    O=Q/'figures-v4';O.mkdir(exist_ok=True)
    result=read(R/'runs/2026-10-09_final_relation_sft_01/outputs/result.json')
    steps=[json.loads(x) for x in (R/'runs/2026-10-09_final_relation_sft_01/logs/train_steps.jsonl').read_text().splitlines()]
    fig,axes=plt.subplots(1,3,figsize=(12,3.6),layout='constrained')
    for ax,key,title in zip(axes,['loss','gradient_norm_before_clip','peak_metal_GiB'],['Mean completion NLL by batch','Raw gradient norm before clip=1','Observed cumulative Metal peak (GiB)']):
        ax.plot([r['step'] for r in steps],[r[key] for r in steps],marker='o',color='#2D5278');ax.set_title(title,fontsize=10);ax.set_xlabel('Update (two different examples each)');ax.grid(alpha=.2)
    axes[2].set_ylim(0,48);fig.suptitle('Final relation14 SFT: 7 updates, 14 examples, 484 supervised tokens',fontsize=11)
    fig.savefig(O/'training-curve.png',dpi=170);fig.savefig(O/'training-curve.svg');plt.close(fig)
    fig,axes=plt.subplots(2,3,figsize=(12,6),layout='constrained')
    for i,split in enumerate(['dev200','regression300']):
        s=read(Q/f'{split}.summary.json')
        for j,m in enumerate(['COMET','BLEU','chrF']):
            ax=axes[i,j]
            if i==1 and j==0:
                ax.axis('off');ax.text(.5,.5,'Regression300 COMET unavailable\nOne retained output exceeds capacity\nNo truncated or subset-average score',ha='center',va='center',transform=ax.transAxes,fontsize=10);continue
            comp=s['comparisons'][m]['pairs'];targets=['G_parent','batch2_dpo','DeepSeek10'];ys=[]
            for y,k in enumerate(targets):
                v=comp['relation14_sft_minus_'+k]
                if v['delta'] is None:ax.text(0,y,'Full-population COMET unavailable',fontsize=8,va='center');continue
                lo,hi=v['ci95'];ax.errorbar(v['delta'],y,xerr=[[v['delta']-lo],[hi-v['delta']]],fmt='o',color='#2D5278',capsize=3)
            ax.axvline(0,color='#999',linestyle='--');ax.set_yticks(range(3),targets);ax.invert_yaxis();ax.set_title(f'{split}: delta {m}',fontsize=10);ax.grid(axis='x',alpha=.2);ax.xaxis.set_major_locator(MaxNLocator(nbins=4));ax.tick_params(axis='x',labelsize=9)
    fig.suptitle('Descriptive paired group-bootstrap intervals; both sets repeatedly explored',fontsize=11)
    fig.savefig(O/'score-differences.png',dpi=170);fig.savefig(O/'score-differences.svg');plt.close(fig)
    print('CREATED_TWO_FIGURES_VISUAL_REVIEW_PENDING')
if __name__=='__main__':main()
