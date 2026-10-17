"""Full-population scientific figures from independently audited observations."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from independent_replay_support_20261004 import *

def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    cfg,summary=read(PROTOCOL),read(REPORT/'summary.json')
    font='/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
    plt.rcParams.update({'font.family':FontProperties(fname=font).get_name(),'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    sources=[item(PROTOCOL),item(REPORT/'summary.json')];figures=[]
    styles=[('batch2_dpo','纯DPO','#2D5278'),('mixed','DPO＋独立回放','#B4872A')]
    def export(fig,name):
        for ext in ['png','svg']:
            p=REPORT/f'replay-{name}.{ext}';fig.savefig(p,dpi=150);figures.append(item(p))
        plt.close(fig)
    fig,axes=plt.subplots(2,3,figsize=(14,8),layout='constrained')
    for ri,(split,title) in enumerate([('dev200','开发200条'),('regression300','已暴露回归300条')]):
        data=summary['splits'][split]
        for ci,metric in enumerate(['COMET','BLEU','chrF']):
            ax=axes[ri,ci]
            for i,(key,label,color) in enumerate(styles):
                value=data['metrics'][metric][key]
                if value is not None:
                    ax.plot(i,value,'o',color=color,markersize=8);ax.annotate(f'{value:.5f}' if metric=='COMET' else f'{value:.3f}',(i,value),xytext=(0,10),textcoords='offset points',ha='center')
            ax.axhline(data['comparisons'][metric]['DeepSeek10_mean'],color='#555',linestyle='--',label='DeepSeek十轮均值')
            for key,label,color in [('G_parent','冻结GRPO起点','#888'),('batch2_sft','原batch2 SFT','#92B09B')]:
                value=data['metrics'][metric][key]
                if value is not None:ax.axhline(value,color=color,linestyle=':',label=label)
            ax.set_xticks([0,1],[x[1] for x in styles]);ax.set_xlim(-.5,1.5);ax.margins(y=.25);ax.set_title(title+' · '+metric);ax.grid(axis='y',alpha=.18);ax.legend(fontsize=8)
    fig.suptitle('固定44对偏好、44次更新：加入44条独立原译回放\n纯DPO精确复算后复用缓存；分数轴放大，各面板标尺不同',fontsize=13);export(fig,'scores')
    fig,axes=plt.subplots(2,2,figsize=(12,7),layout='constrained')
    contrasts=[('mixed_minus_batch2_dpo','回放减纯DPO'),('mixed_minus_batch2_sft','回放减原SFT'),('mixed_minus_G_parent','回放减父模型'),('mixed_minus_DeepSeek10','回放减DeepSeek')]
    for ri,(split,title) in enumerate([('dev200','开发200条'),('regression300','已暴露回归300条')]):
        for ci,metric in enumerate(['COMET','BLEU']):
            ax=axes[ri,ci]
            for i,(key,label) in enumerate(contrasts):
                value=summary['splits'][split]['comparisons'][metric]['pairs'][key]
                if value['ci95'] is not None:ax.hlines(3-i,*value['ci95'],color='#2D5278');ax.plot(value['delta'],3-i,'o',color='#B4872A')
            ax.axvline(0,color='#777',linestyle='--');ax.set_yticks([3,2,1,0],[x[1] for x in contrasts]);ax.set_ylim(-.5,3.5);ax.set_title(title);ax.set_xlabel(metric+'差值及95%描述区间');ax.grid(axis='x',alpha=.18)
    fig.suptitle('分组配对重采样2000次，DeepSeek包含轮次波动\n回放多1661监督token和计算量；开发/回归均已多次暴露',fontsize=13);export(fig,'intervals')
    fig,axes=plt.subplots(3,2,figsize=(12,11),layout='constrained')
    logs={};nodes=[0,22,44]
    for arm,label,color in [('control','纯DPO复算','#2D5278'),('mixed','DPO＋独立回放','#B4872A')]:
        run=ROOT/cfg['arms'][arm]['run'];steps=read_jsonl(run/'logs/train_steps.jsonl');logs[arm]=steps;sources.append(item(run/'logs/train_steps.jsonl'))
        x=[r['step'] for r in steps];loss=np.array([r['dpo_loss'] for r in steps])
        axes[0,0].plot(x,loss,color=color,alpha=.2,linewidth=.6);axes[0,0].plot(x,[np.mean(loss[max(0,i-8):i+1]) for i in range(44)],color=color,label=label)
        paths=[run/f'outputs/valid_step_{n:04}.json' for n in nodes];sources += [item(p) for p in paths]
        axes[1,0].plot(nodes,[read(p)['loss'] for p in paths],color=color,marker='o',label=label)
        axes[1,1].plot(x,[r['gradient_norm_before_clip'] for r in steps],color=color,label=label)
        axes[2,0].plot(x,[r['peak_metal_gb'] for r in steps],color=color,label=label)
    mixed=logs['mixed'];x=[r['step'] for r in mixed]
    loss=np.array([r['replay']['loss'] for r in mixed]);weights=np.array([r['replay_tokens'] for r in mixed])
    axes[0,1].plot(x,loss,color='#B4872A',alpha=.2,linewidth=.6);axes[0,1].plot(x,[np.average(loss[max(0,i-8):i+1],weights=weights[max(0,i-8):i+1]) for i in range(44)],color='#B4872A',label='回放CE 9步token加权')
    for key,label,color in [('dpo_raw_gradient_norm','偏好梯度','#2D5278'),('replay_raw_gradient_norm','独立回放梯度','#B4872A')]:
        axes[2,1].plot(x,[r['replay'][key] for r in mixed],label=label,color=color)
    titles=['DPO分项损失：原始值与9步均值','独立回放CE：原始值与9步加权均值','完整200条原生验证loss','裁剪前组合梯度范数','累计Metal峰值，含数值探针（GB）','混合条件各原始分项梯度范数']
    for ax,title in zip(axes.flat,titles):ax.set_title(title);ax.set_xlabel('更新步数');ax.grid(axis='y',alpha=.18);ax.legend(fontsize=8)
    axes[1,0].set_xticks(nodes);axes[1,1].axhline(1,color='#888',linestyle=':')
    axes[2,0].set_ylim(0,48);axes[2,0].set_yticks([0,16,32,48])
    axes[2,0].ticklabel_format(axis='y',style='plain',useOffset=False)
    axes[2,0].text(.02,.85,'两组累计峰值约39.85 GB',transform=axes[2,0].transAxes)
    fig.suptitle('lambda=1；先累加平均DPO梯度与回放梯度，再只裁剪一次\n6888原译＋6678负例token；混合条件另1661回放token，训练拟合不是泛化质量',fontsize=13);export(fig,'training')
    save(REPORT/'figure-source.json',{'sources':sources,'font':font,'figures':figures,'visual_review':'PENDING'},exclusive=True)

if __name__=='__main__':main()
