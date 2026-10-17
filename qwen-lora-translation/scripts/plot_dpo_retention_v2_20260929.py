"""Audited scientific figures for alpha0 versus alpha1."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from retention_support_v2_20260929 import *

def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    cfg,s=read(PROTOCOL),read(REPORT/'summary.json')
    font='/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
    plt.rcParams.update({'font.family':FontProperties(fname=font).get_name(),'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    sources=[item(PROTOCOL),item(REPORT/'summary.json')];figures=[]
    styles=[('dpo','纯DPO','#2D5278'),('anchored','DPO＋原译保持','#B4872A')]
    def export(fig,name):
        for ext in ['png','svg']:
            p=REPORT/f'dpo-retention-{name}.{ext}';fig.savefig(p,dpi=150);figures.append(item(p))
        plt.close(fig)
    fig,axes=plt.subplots(2,3,figsize=(14,8),layout='constrained')
    for ri,(split,title) in enumerate([('dev200','开发200条'),('regression300','已暴露回归300条')]):
        d=s['splits'][split]
        for ci,metric in enumerate(['COMET','BLEU','chrF']):
            a=axes[ri,ci]
            for i,(key,label,color) in enumerate(styles):
                v=d['metrics'][metric][key]
                if v is not None:
                    a.plot(i,v,'o',color=color,markersize=8)
                    a.annotate(f'{v:.5f}' if metric=='COMET' else f'{v:.3f}',(i,v),xytext=(0,10),textcoords='offset points',ha='center')
            a.axhline(d['comparisons'][metric]['DeepSeek10_mean'],color='#555',linestyle='--',label='DeepSeek十轮均值')
            v=d['metrics'][metric]['G_parent']
            if v is not None:a.axhline(v,color='#888',linestyle=':',label='原GRPO起点')
            a.set_xticks([0,1],[x[1] for x in styles]);a.set_xlim(-.5,1.5);a.margins(y=.25);a.set_title(title+' · '+metric);a.grid(axis='y',alpha=.18);a.legend(fontsize=8)
    fig.suptitle('同27对、同54步：只增加原译平均交叉熵，alpha固定为1\n全量质量指标；分数轴放大显示实际差异，各面板标尺不同',fontsize=13);export(fig,'scores')
    fig,axes=plt.subplots(2,2,figsize=(12,7),layout='constrained')
    contrasts=[('anchored_minus_dpo','组合减纯DPO'),('anchored_minus_DeepSeek10','组合减DeepSeek'),('anchored_minus_sft','组合减正例SFT')]
    for ri,(split,title) in enumerate([('dev200','开发200条'),('regression300','已暴露回归300条')]):
        for ci,m in enumerate(['COMET','BLEU']):
            a=axes[ri,ci]
            for i,(key,label) in enumerate(contrasts):
                v=s['splits'][split]['comparisons'][m]['pairs'][key]
                if v['ci95'] is not None:a.hlines(2-i,*v['ci95'],color='#2D5278');a.plot(v['delta'],2-i,'o',color='#B4872A')
            a.axvline(0,color='#777',linestyle='--');a.set_yticks([2,1,0],[x[1] for x in contrasts]);a.set_ylim(-.5,2.5);a.set_title(title);a.set_xlabel(m+'差值及95%描述区间');a.grid(axis='x',alpha=.18)
    fig.suptitle('文本组配对重采样2000次；DeepSeek比较含轮次波动\n开发与回归均已探索，区间不能充当新的独立确认',fontsize=13);export(fig,'intervals')
    fig,axes=plt.subplots(3,2,figsize=(12,11),layout='constrained')
    for arm,label,color in [('dpo_control','纯DPO重放','#2D5278'),('anchored','DPO＋原译保持','#B4872A')]:
        run=ROOT/cfg['arms'][arm]['run'];logs=read_jsonl(run/'logs/train_steps.jsonl');assert len(logs)==54
        sources.append(item(run/'logs/train_steps.jsonl'));x=[r['step'] for r in logs]
        for a,field in [(axes[0,0],'dpo_component'),(axes[0,1],'chosen_NLL')]:
            weights=np.array([r['chosen_tokens'] if field=='chosen_NLL' else 1 for r in logs])
            y=np.array([r[field] for r in logs]);sm=[np.average(y[max(0,i-8):i+1],weights=weights[max(0,i-8):i+1]) for i in range(54)]
            a.plot(x,y,color=color,alpha=.18,linewidth=.6);a.plot(x,sm,color=color,label=label)
        paths=[run/f'outputs/valid_step_{n:04}.json' for n in [0,27,54]];sources.extend(item(p) for p in paths)
        axes[1,0].plot([0,27,54],[read(p)['loss'] for p in paths],color=color,marker='o',label=label)
        for a,key in [(axes[1,1],'gradient_norm_before_clip'),(axes[2,0],'peak_metal_gb'),(axes[2,1],'preference_margin')]:a.plot(x,[r[key] for r in logs],color=color,label=label)
    titles=['DPO项：原始值与9步均值','原译NLL：原始值与9步token加权均值','原生精度开发200验证loss','裁剪前梯度范数','累计Metal内存峰值（十进制GB）','更新前训练对偏好margin']
    for a,t in zip(axes.flat,titles):a.set_title(t);a.set_xlabel('更新步数');a.grid(axis='y',alpha=.18);a.legend(fontsize=8)
    axes[1,0].set_xticks([0,27,54]);axes[2,1].axhline(0,color='#888',linestyle=':')
    fig.suptitle('两组各54步：3056原译token＋3032负例token\n分开观察DPO项和原译项；训练偏好拟合不能替代未见文本质量',fontsize=13);export(fig,'training')
    save(REPORT/'figure-source.json',{'sources':sources,'font':font,'figures':figures,'visual_review':'PENDING'},exclusive=True)

if __name__=='__main__':main()
