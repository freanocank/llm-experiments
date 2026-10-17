"""Audited plots: broader real data and same-data SFT/DPO objectives."""
import math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from coverage_accum_support_20261003 import *


def main():
    assert read(REPORT / 'independent-audit.json')['status'] == 'PASS'
    cfg, summary = read(PROTOCOL), read(REPORT / 'summary.json')
    font = '/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
    plt.rcParams.update({'font.family':FontProperties(fname=font).get_name(), 'font.size':10,
        'axes.spines.top':False, 'axes.spines.right':False})
    sources, figures = [item(PROTOCOL), item(REPORT / 'summary.json')], []
    styles = [('sft','batch2 SFT','#2D5278'),('dpo','batch2 DPO','#B4872A')]

    def export(fig, name):
        for ext in ['png','svg']:
            p = REPORT / f'coverage-{name}.{ext}'; fig.savefig(p,dpi=150); figures.append(item(p))
        plt.close(fig)

    fig, axes = plt.subplots(2,3,figsize=(14,8),layout='constrained')
    for ri,(split,title) in enumerate([('dev200','开发200条'),('regression300','已暴露回归300条')]):
        data = summary['splits'][split]
        for ci,metric in enumerate(['COMET','BLEU','chrF']):
            ax = axes[ri,ci]
            for i,(key,label,color) in enumerate(styles):
                val = data['metrics'][metric][key]
                if val is not None:
                    ax.plot(i,val,'o',color=color,markersize=8)
                    ax.annotate(f'{val:.5f}' if metric=='COMET' else f'{val:.3f}',(i,val),xytext=(0,10),textcoords='offset points',ha='center')
            ax.axhline(data['comparisons'][metric]['DeepSeek10_mean'],color='#555',linestyle='--',label='DeepSeek十轮均值')
            for key, label, color in [('G_parent','冻结GRPO起点','#888'),('batch1_dpo','冻结batch1 DPO','#A9BAC8'),('batch1_sft','冻结batch1 SFT','#92B09B')]:
                v = data['metrics'][metric][key]
                if v is not None:
                    ax.axhline(v,color=color,linestyle=':',label=label)
            ax.set_xticks([0,1],[x[1] for x in styles]);ax.set_xlim(-.5,1.5);ax.margins(y=.25)
            ax.set_title(title+' · '+metric);ax.grid(axis='y',alpha=.18);ax.legend(fontsize=8)
    fig.suptitle('同44对真实数据，有效batch2固定44次更新：SFT与DPO\n完整评分；分数轴放大显示差异，各面板标尺不同',fontsize=13)
    export(fig,'scores')
    fig, axes = plt.subplots(2,2,figsize=(12,7),layout='constrained')
    contrasts = [('dpo_minus_sft','batch2 DPO减batch2 SFT'),('dpo_minus_batch1_dpo','batch2 DPO减batch1 DPO'),('sft_minus_batch1_sft','batch2 SFT减batch1 SFT'),('dpo_minus_DeepSeek10','batch2 DPO减DeepSeek')]
    for ri,(split,title) in enumerate([('dev200','开发200条'),('regression300','已暴露回归300条')]):
        for ci,metric in enumerate(['COMET','BLEU']):
            ax = axes[ri,ci]
            for i,(key,label) in enumerate(contrasts):
                v = summary['splits'][split]['comparisons'][metric]['pairs'][key]
                if v['ci95'] is not None:
                    ax.hlines(3-i,*v['ci95'],color='#2D5278');ax.plot(v['delta'],3-i,'o',color='#B4872A')
            ax.axvline(0,color='#777',linestyle='--');ax.set_yticks([3,2,1,0],[x[1] for x in contrasts]);ax.set_ylim(-.5,3.5)
            ax.set_title(title);ax.set_xlabel(metric+'差值及95%描述区间');ax.grid(axis='x',alpha=.18)
    fig.suptitle('分组配对重采样2000次；DeepSeek比较含轮次波动\n与batch1相比，更新次数从88降为44；不能单独归因于裁剪',fontsize=13)
    export(fig,'intervals')
    fig, axes = plt.subplots(3,2,figsize=(12,11),layout='constrained')
    nodes = [0,*cfg['checkpoints']]
    for arm,label,color in styles:
        run = ROOT / cfg['arms'][arm]['run']; logs = read_jsonl(run/'logs/train_steps.jsonl')
        assert len(logs)==cfg['steps'];sources.append(item(run/'logs/train_steps.jsonl'))
        x = [r['step'] for r in logs]
        nll = np.array([-r['chosen_logp']/r['chosen_tokens'] for r in logs])
        weights = np.array([r['chosen_tokens'] for r in logs])
        mean = [np.average(nll[max(0,i-8):i+1],weights=weights[max(0,i-8):i+1]) for i in range(len(logs))]
        axes[0,0].plot(x,nll,color=color,alpha=.18,linewidth=.6);axes[0,0].plot(x,mean,color=color,label=label)
        if arm=='dpo':
            loss = np.array([r['loss'] for r in logs])
            axes[0,1].plot(x,loss,color=color,alpha=.18,linewidth=.6)
            axes[0,1].plot(x,[np.mean(loss[max(0,i-8):i+1]) for i in range(len(logs))],color=color,label=label)
        paths = [run/f'outputs/valid_step_{n:04}.json' for n in nodes];sources += [item(p) for p in paths]
        axes[1,0].plot(nodes,[read(p)['loss'] for p in paths],color=color,marker='o',label=label)
        for ax,key in [(axes[1,1],'gradient_norm_before_clip'),(axes[2,0],'peak_metal_gb'),(axes[2,1],'preference_margin')]:
            ax.plot(x,[r[key] for r in logs],color=color,label=label)
    titles = ['原译NLL：原始值与9步token加权均值','DPO优化损失：原始值与9步均值',
        '全200条原生精度验证loss','各自目标的裁剪前梯度范数','累计Metal内存峰值（十进制GB）','更新前两对平均偏好margin']
    for ax,title in zip(axes.flat,titles):
        ax.set_title(title);ax.set_xlabel('更新步数');ax.grid(axis='y',alpha=.18);ax.legend(fontsize=8)
    axes[1,0].set_xticks(nodes);axes[2,1].axhline(0,color='#888',linestyle=':')
    axes[1,1].axhline(cfg['gradient_clip'],color='#888',linestyle=':',label='全局裁剪阈值1')
    axes[1,1].legend(fontsize=8)
    fig.suptitle('每组44次更新、88次样本曝光、6888原译token；DPO另优化6678负例token\n目标与计算量不同；训练拟合不能替代未见文本质量',fontsize=13)
    export(fig,'training')
    save(REPORT/'figure-source.json',{'sources':sources,'font':font,'figures':figures,'visual_review':'PENDING'},exclusive=True)


if __name__=='__main__':
    main()
