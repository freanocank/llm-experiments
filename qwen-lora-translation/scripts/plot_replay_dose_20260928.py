"""Standalone publication-ready plots of replay dose and reconstruction records."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from replay_dose_support_20260928_v2 import *

def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    cfg,summary=read(PROTOCOL),read(REPORT/'summary.json');sources=[item(PROTOCOL),item(REPORT/'summary.json')]
    font='/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
    plt.rcParams.update({'font.family':FontProperties(fname=font).get_name(),'axes.spines.top':False,'axes.spines.right':False,'font.size':10})
    styles=[('random_matched','随机匹配','#2D5278','o'),('targeted','复杂变量','#B4872A','s')]
    fig,ax=plt.subplots(2,3,figsize=(14,8),layout='constrained')
    for row,(split,pop) in enumerate([('dev200','开发200条'),('regression300','暴露回归300条')]):
        d=summary['splits'][split]
        for col,metric in enumerate(['COMET','BLEU','chrF']):
            a=ax[row,col]
            for arm,label,color,marker in styles:
                values=[d['metrics'][metric]['G_parent']]+[d['metrics'][metric][arm+f'_{s:03}'] for s in [64,128,256]]
                a.plot([0,64,128,256],[np.nan if v is None else v for v in values],color=color,marker=marker,label=label)
            a.axhline(d['comparisons'][metric]['DeepSeek10_mean'],color='#555555',linestyle='--',label='DeepSeek十轮均值')
            a.set_title(pop+' · '+metric);a.set_xlabel('回放更新步数');a.set_ylabel(metric);a.set_xticks([0,64,128,256]);a.grid(axis='y',alpha=.18);a.legend(fontsize=8)
    fig.suptitle('同一GRPO起点的回放剂量比较\n点值为完整人群评分；COMET空点表示整组不可评分，未以子集均分替代',fontsize=13)
    for ext in ['png','svg']:fig.savefig(REPORT/f'replay-dose-scores.{ext}',dpi=160)
    plt.close(fig)
    fig,ax=plt.subplots(2,2,figsize=(12,8),layout='constrained')
    for row,(split,pop) in enumerate([('dev200','开发200条'),('regression300','暴露回归300条')]):
        for col,metric in enumerate(['COMET','BLEU']):
            a=ax[row,col];positions=[];labels=[]
            for i,(arm,label,color,marker) in enumerate(styles):
                for j,step in enumerate([64,128,256]):
                    v=summary['splits'][split]['comparisons'][metric]['pairs'][f'{arm}_{step:03}_minus_DeepSeek10'];y=5-(i*3+j)
                    positions.append(y);labels.append(label+str(step)+'步')
                    if v['delta'] is not None:
                        lo,hi=v['ci95'];a.errorbar(v['delta'],y,xerr=[[v['delta']-lo],[hi-v['delta']]],color=color,marker=marker,capsize=3,linestyle='none')
                    else:
                        a.text(.98,y,'整组不可评分',transform=a.get_yaxis_transform(),ha='right',va='center',fontsize=9,color='#555555')
            a.axvline(0,color='#555555',linestyle='--');a.set_yticks(positions,labels);a.set_xlabel(metric+'差值（回放−DeepSeek十轮）');a.set_title(pop);a.grid(axis='x',alpha=.18)
    fig.suptitle('与DeepSeek的差值及95%描述性区间\n文本分组配对重采样2000次，含DeepSeek轮次波动；重复探索，不能视作独立确认',fontsize=13)
    for ext in ['png','svg']:fig.savefig(REPORT/f'replay-dose-intervals.{ext}',dpi=160)
    plt.close(fig)
    fig,ax=plt.subplots(2,2,figsize=(12,7.2),layout='constrained')
    for arm,label,color,marker in styles:
        run=ROOT/cfg['arms'][arm]['reconstruction_run'];old=ROOT/cfg['arms'][arm]['original_run'];logs=read_jsonl(run/'logs/train_steps.jsonl');sources.append(item(run/'logs/train_steps.jsonl'))
        loss=np.array([r['loss'] for r in logs]);tokens=np.array([r['supervised_tokens'] for r in logs]);x=np.arange(1,129)
        smooth=np.array([np.sum(loss[max(0,i-31):i+1]*tokens[max(0,i-31):i+1])/np.sum(tokens[max(0,i-31):i+1]) for i in range(128)])
        ax[0,0].plot(x,loss,color=color,alpha=.15,linewidth=.7);ax[0,0].plot(x,smooth,color=color,label=label)
        paths=[(old if n==256 else run)/f'outputs/valid_step_{n:04}.json' for n in [0,64,128,256]];sources.extend(item(p) for p in paths)
        ax[0,1].plot([0,64,128,256],[read(p)['loss'] for p in paths],color=color,marker=marker,label=label)
        ax[1,0].plot(x,[r['gradient_norm_before_clip'] for r in logs],color=color,alpha=.8,label=label)
        ax[1,1].plot(x,[r['peak_metal_gb'] for r in logs],color=color,label=label)
    for a,title,y in [(ax[0,0],'训练损失：原始值与32步监督token加权均值','交叉熵'),(ax[0,1],'开发200条验证损失（256步引用原运行）','交叉熵'),(ax[1,0],'裁剪前梯度范数','范数'),(ax[1,1],'复现进程累计Metal内存峰值','十进制GB')]:
        a.set_title(title);a.set_xlabel('回放更新步数');a.set_ylabel(y);a.grid(axis='y',alpha=.18);a.legend(fontsize=9)
    ax[0,1].set_xticks([0,64,128,256]);fig.suptitle('两臂各128步精确重放：补存64步权重\n全部逐步loss/梯度范数及128步权重/Adam张量与原运行完全一致',fontsize=13)
    for ext in ['png','svg']:fig.savefig(REPORT/f'replay-dose-training.{ext}',dpi=160)
    plt.close(fig)
    figures=[item(REPORT/f'replay-dose-{name}.{ext}') for name in ['scores','intervals','training'] for ext in ['png','svg']]
    save(REPORT/'figure-source.json',{'sources':sources,'figures':figures,'font':font,'scope':'exploratory development and already exposed regression; numeric dose axes'},exclusive=True)
    print('Three complete figures rendered; visual verification pending.')

if __name__=='__main__':main()
