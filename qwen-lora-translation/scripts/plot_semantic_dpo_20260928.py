"""Standalone scientific figures from the audited semantic preference experiment."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from semantic_dpo_support_v2_20260928 import ROOT, REPORT, PROTOCOL, read, read_jsonl, item, save


def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    cfg, summary = read(PROTOCOL), read(REPORT/'summary.json')
    font='/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
    plt.rcParams.update({'font.family':FontProperties(fname=font).get_name(),'font.size':10,
                         'axes.spines.top':False,'axes.spines.right':False})
    styles=[('sft','正例SFT','#2D5278','o'),('dpo','DPO偏好','#B4872A','s')]
    sources=[item(PROTOCOL),item(REPORT/'summary.json')]
    figures=[]
    def export(fig,name):
        for ext in ['png','svg']:
            p=REPORT/f'semantic-dpo-{name}.{ext}';fig.savefig(p,dpi=160);figures.append(item(p))
        plt.close(fig)
    fig,axes=plt.subplots(2,3,figsize=(14,8),layout='constrained')
    for ri,(split,title) in enumerate([('dev200','开发200条'),('regression300','已曝光回归300条')]):
        d=summary['splits'][split]
        for ci,metric in enumerate(['COMET','BLEU','chrF']):
            a=axes[ri,ci]
            for i,(arm,label,color,marker) in enumerate(styles):
                v=d['metrics'][metric][arm]
                if v is not None:
                    a.plot(i,v,marker=marker,color=color,linestyle='none',markersize=8)
                    a.annotate(f'{v:.5f}' if metric=='COMET' else f'{v:.3f}',(i,v),xytext=(0,10),textcoords='offset points',ha='center')
                else:a.text(i,.5,'无法完整评分',transform=a.get_xaxis_transform(),ha='center')
            a.axhline(d['comparisons'][metric]['DeepSeek10_mean'],color='#555555',linestyle='--',label='DeepSeek十轮均值')
            parent=d['metrics'][metric]['G_parent']
            if parent is not None:a.axhline(parent,color='#888888',linestyle=':',label='未回放GRPO起点')
            a.set_xticks([0,1],['正例SFT','DPO偏好']);a.set_xlim(-.5,1.5);a.margins(y=.2)
            a.set_title(title+' · '+metric);a.grid(axis='y',alpha=.18);a.legend(fontsize=8)
    fig.suptitle('相同27条、各54次更新：正例SFT与DPO偏好对照\n全量COMET、BLEU与chrF；分数坐标放大显示实际差异，开发/回归各自标尺',fontsize=13)
    export(fig,'scores')
    fig,axes=plt.subplots(2,2,figsize=(12,7),layout='constrained')
    for ri,(split,title) in enumerate([('dev200','开发200条'),('regression300','已曝光回归300条')]):
        for ci,metric in enumerate(['COMET','BLEU']):
            a=axes[ri,ci]
            pairs=[('dpo_minus_sft','DPO减SFT','#B4872A'),('dpo_minus_DeepSeek10','DPO减DeepSeek','#B4872A'),('sft_minus_DeepSeek10','SFT减DeepSeek','#2D5278')]
            for i,(key,label,color) in enumerate(pairs):
                v=summary['splits'][split]['comparisons'][metric]['pairs'][key]
                if v['ci95'] is not None:
                    a.hlines(2-i,*v['ci95'],color=color);a.plot(v['delta'],2-i,'o',color=color)
                else:a.text(0,2-i,'不可计算',va='center')
            a.axvline(0,color='#555555',linestyle='--');a.set_yticks([2,1,0],[p[1] for p in pairs]);a.set_ylim(-.5,2.5)
            a.set_title(title);a.set_xlabel(metric+'差值及95%描述性区间');a.grid(axis='x',alpha=.18)
    fig.suptitle('文本组配对重采样2000次，DeepSeek比较含API轮次波动\n开发与回归均已用于探索，区间不构成新的独立确认',fontsize=13)
    export(fig,'intervals')
    fig,axes=plt.subplots(3,2,figsize=(12,11),layout='constrained')
    for ai,(arm,label,color,marker) in enumerate(styles):
        run=ROOT/cfg['arms'][arm]['run'];logs=read_jsonl(run/'logs/train_steps.jsonl');assert len(logs)==54
        sources.append(item(run/'logs/train_steps.jsonl'));x=[r['step'] for r in logs]
        loss=np.array([r['loss'] for r in logs]);den=np.array([r['chosen_tokens'] if arm=='sft' else 1 for r in logs])
        smooth=[np.average(loss[max(0,i-8):i+1],weights=den[max(0,i-8):i+1]) for i in range(54)]
        axes[0,ai].plot(x,loss,color=color,alpha=.22,linewidth=.8,label='逐步目标');axes[0,ai].plot(x,smooth,color=color,label='9步均值')
        axes[0,ai].set_title(label+'训练目标');axes[0,ai].set_ylabel('正例平均交叉熵' if arm=='sft' else '成对DPO损失')
        paths=[run/f'outputs/valid_step_{s:04}.json' for s in [0,27,54]];sources.extend(item(p) for p in paths)
        axes[1,0].plot([0,27,54],[read(p)['loss'] for p in paths],color=color,marker=marker,label=label)
        axes[1,1].plot(x,[r['gradient_norm_before_clip'] for r in logs],color=color,label=label)
        axes[2,0].plot(x,[r['peak_metal_gb'] for r in logs],color=color,label=label)
        axes[2,1].plot(x,[r['preference_margin'] for r in logs],color=color,label=label)
    for a,title,unit in [(axes[1,0],'原生精度全200条验证loss','平均交叉熵'),(axes[1,1],'裁剪前梯度范数','范数'),
                         (axes[2,0],'累计Metal内存峰值','十进制GB'),(axes[2,1],'更新前训练对偏好margin','beta乘相对log概率差')]:
        a.set_title(title);a.set_ylabel(unit)
    for a in axes.flat:
        a.set_xlabel('更新步数');a.grid(axis='y',alpha=.18);a.legend(fontsize=8)
    axes[1,0].set_xticks([0,27,54]);axes[2,1].axhline(0,color='#888888',linestyle=':')
    fig.suptitle('各54步；相同3056个正例token，DPO另优化3032个负例token\n训练目标含义不同，分别展示；偏好margin只反映训练拟合，不代表未见文本质量',fontsize=13)
    export(fig,'training')
    save(REPORT/'figure-source.json',{'sources':sources,'font':font,'figures':figures,'visual_review':'PENDING'},exclusive=True)


if __name__=='__main__':main()
