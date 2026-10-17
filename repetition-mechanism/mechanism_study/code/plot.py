"""Standalone scientific figures; no inference and no interactive dependency."""
import json
import math
import os
from collections import defaultdict

from common import ROOT,load_jsonl
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'support/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

font_manager.fontManager.addfont('/Library/Fonts/Arial Unicode.ttf')
plt.rcParams.update({'font.family':'Arial Unicode MS','font.size':10,
    'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':150,
    'savefig.facecolor':'white','axes.unicode_minus':False,
    'svg.hashsalt':'repetition-mechanism-20260919'})
OUT=ROOT/'figures'
OUT.mkdir(exist_ok=True)

def save(fig,name):
    fig.savefig(OUT/(name+'.png'),bbox_inches='tight',dpi=180)
    fig.savefig(OUT/(name+'.svg'),bbox_inches='tight')
    plt.close(fig)


def main():
    data=json.loads((ROOT/'analysis/derived_results.json').read_text())
    fixed=data['fixed_answers']
    variants=['qwen7b_base_plain','qwen7b_base_chat','qwen7b_instruct_plain','qwen7b_instruct_chat']
    labels=['Base / 普通文本','Base / 聊天格式','Instruct / 普通文本','Instruct / 聊天格式']
    colors=['#246b8f','#72b4d1','#a04426','#e5a466']
    fig,axes=plt.subplots(1,2,figsize=(12,4.5),sharey=True)
    for ax,term in zip(axes,['craft','support']):
        for k,(variant,label,color) in enumerate(zip(variants,labels,colors)):
            rr={r['shots']:r for r in fixed if r['term']==term and r['variant']==variant}
            x=np.arange(3)+(k-1.5)*.19
            ax.bar(x,[100*rr[n]['next']['eos_probability'] for n in [0,1,8]],width=.18,label=label,color=color)
        ax.set_xticks(range(3),['0','1','8']);ax.set_ylim(0,105)
        ax.set_title(term+'：给定“'+('制作' if term=='craft' else '支持')+'”之后')
        ax.set_xlabel('输入中的已完成示例组数')
    axes[0].set_ylabel('下一 token 为结束标记的概率（%）')
    axes[1].legend(loc='upper left',bbox_to_anchor=(1.01,1),frameon=False)
    fig.suptitle('固定回答前缀的诊断，不是自然译文质量比较',fontsize=13)
    fig.tight_layout();save(fig,'01_answer_boundary')

    fig,axes=plt.subplots(2,2,figsize=(12,8),sharex=True,sharey=True)
    shot_colors={0:'#3a6ea5',1:'#d59438',8:'#8561a8'}
    for i,family in enumerate(['base','instruct']):
        for j,term in enumerate(['craft','support']):
            ax=axes[i,j]
            for r in fixed:
                if r['family']!=family or r['term']!=term:continue
                ax.plot(range(1,29),[p['eos_vs_best_non_eos'] for p in r['layer_readouts']],
                    color=shot_colors[r['shots']],ls='-' if r['prompt_style']=='plain' else '--',
                    label=f"{r['shots']}组 / "+('普通' if r['prompt_style']=='plain' else '聊天'))
            ax.axhline(0,color='#777',lw=.8)
            ax.set_title(f'{family.title()} / {term}')
            ax.set_xlabel('已完成的计算块数');ax.set_ylabel('最强结束项 − 最强非结束项')
    axes[0,1].legend(loc='upper left',bbox_to_anchor=(1.01,1),frameon=False)
    fig.suptitle('逐层词表投影：零线上方表示该读法中结束项领先',fontsize=13)
    fig.tight_layout();save(fig,'02_layer_readouts')

    patches=load_jsonl(ROOT/'runs/instruct/patches.jsonl')
    pair_names=['shots_craft_plain_0_8','format_craft_8','format_support_8']
    pair_titles=['craft：示例组数','craft：输入格式','support：输入格式']
    fig,axes=plt.subplots(3,2,figsize=(12,11),sharex=True,sharey=True)
    for i,pair in enumerate(pair_names):
        rr=[r for r in patches if r['pair_id']==pair]
        targets=sorted({r['target'] for r in rr})
        for j,target in enumerate(targets):
            ax=axes[i,j];selected=[r for r in rr if r['target']==target]
            for arm,label,color in [('source','跨条件供体','#8e3b46'),('self','自替换','#777777'),('same_class','同类停止行为供体','#3a6ea5')]:
                vals=sorted([r for r in selected if r['arm']==arm],key=lambda r:r['block'])
                ax.plot([r['block'] for r in vals],[r['next']['eos_probability']*100 for r in vals],
                    'o-',color=color,label=label)
            rand={b:[r['next']['eos_probability']*100 for r in selected if r['block']==b and r['arm'].startswith('random_')] for b in [7,14,21,25]}
            ax.fill_between(list(rand),[min(v) for v in rand.values()],[max(v) for v in rand.values()],color='#d5bc83',alpha=.45,label='3个等距离随机方向范围')
            ax.plot(list(rand),[np.mean(v) for v in rand.values()],ls=':',color='#9d804b')
            dest=target.replace('qwen7b_instruct_','').replace('__fixed_answer','').replace('__',' / ')
            ax.set_title(pair_titles[i]+'；接收侧 '+dest,fontsize=10)
            ax.set_ylim(-3,103);ax.set_xticks([7,14,21,25]);ax.set_xlabel('只替换一次的计算块位置')
            ax.set_ylabel('下一 token 结束概率（%）')
    axes[0,1].legend(loc='upper left',bbox_to_anchor=(1.01,1),frameon=False)
    fig.suptitle('相同回答前缀下的双向状态替换：所有预定层和对照',fontsize=13)
    fig.tight_layout();save(fig,'03_stopping_interventions')

    loops=data['loop_dose'];cases=sorted({r['record_id'] for r in loops})
    fig,axes=plt.subplots(len(cases),2,figsize=(12,max(3.5,3.1*len(cases))),squeeze=False)
    for i,case in enumerate(cases):
        rr=[r for r in loops if r['record_id']==case]
        for j,(field,ylabel) in enumerate([('mean_token_probability','下一轮 token 的平均概率（%）'),('winner_rate','下一轮 token 排名第一的比例（%）')]):
            ax=axes[i,j];dose=sorted([r for r in rr if r['history_control']=='repeat'],key=lambda r:r['copies'])
            x=[r['copies'] for r in dose];y=[100*r[field] for r in dose]
            ax.plot(x,y,'o-',color='#3a6ea5',label='相同循环历史')
            for n,v in zip(x,y):ax.annotate(f'{v:.1f}',(n,v),xytext=(3,-14 if v>95 else 7),textcoords='offset points',fontsize=9)
            ctr=[r for r in rr if r['history_control']!='repeat']
            ax.scatter([8]*len(ctr),[100*r[field] for r in ctr],marker='x',s=60,color='#a04426',label='前7份打乱，最近1份保留')
            ax.set_xticks([1,2,4,8]);ax.set_ylim(-3,106);ax.set_xlabel('已经接入的循环份数');ax.set_ylabel(ylabel)
            ax.set_title(case.replace('qwen7b_','').replace('__',' / '),fontsize=10)
    axes[0,1].legend(loc='upper left',bbox_to_anchor=(1.01,1),frameon=False)
    fig.suptitle('循环历史诊断：来源为真实循环，历史份数是额外构造条件',fontsize=13)
    fig.tight_layout(rect=(0,0,1,.972));save(fig,'04_loop_history')

    loop_patches=[r for r in patches if r['pair_id'].startswith('loop_')]
    cases=sorted({r['pair_id'] for r in loop_patches})
    if cases:
        fig,axes=plt.subplots(len(cases),2,figsize=(12,3.8*len(cases)),squeeze=False,sharey=True)
        for i,pair in enumerate(cases):
            rr=[r for r in loop_patches if r['pair_id']==pair]
            for j,target in enumerate(sorted({r['target'] for r in rr})):
                ax=axes[i,j];selected=[r for r in rr if r['target']==target]
                for arm,label,col in [('source','1/8份历史的另一侧供体','#8e3b46'),('self','自替换','#777777'),('same_cycle_history','4份历史供体','#3a6ea5')]:
                    vals=sorted([r for r in selected if r['arm']==arm],key=lambda r:r['block'])
                    ax.plot([r['block'] for r in vals],[r['same_cycle_prefix_tokens'] for r in vals],'o-',color=col,label=label)
                rand={b:[r['same_cycle_prefix_tokens'] for r in selected if r['block']==b and r['arm'].startswith('random_')] for b in [7,14,21,25]}
                ax.fill_between(list(rand),[min(v) for v in rand.values()],[max(v) for v in rand.values()],color='#d5bc83',alpha=.45,label='等距离随机范围')
                ax.set_ylim(-1,50);ax.set_xticks([7,14,21,25]);ax.set_xlabel('替换位置（block）')
                ax.set_ylabel('偏离前，仍沿原循环生成的 token 数')
                ax.set_title('接收侧 '+target.replace('qwen7b_','').replace('__',' / '),fontsize=10)
        axes[0,1].legend(loc='upper left',bbox_to_anchor=(1.01,1),frameon=False)
        fig.suptitle('循环位置干预；48 表示本观察窗口内未偏离，不代表永不结束',fontsize=12)
        fig.tight_layout();save(fig,'05_loop_interventions')
    print('Figures written:',*[p.name for p in sorted(OUT.glob('*.png'))])


if __name__=='__main__':main()
