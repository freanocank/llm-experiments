"""Actual full-population scores and traces for the fixed53-pair DPO endpoint."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, FormatStrFormatter
from matplotlib.font_manager import FontProperties
from deployment_error_support_20261008 import *


def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    cfg=read(PROTOCOL);summary=read(REPORT/'summary.json');sources=[item(PROTOCOL),item(REPORT/'summary.json')];figures=[]
    plt.rcParams.update({'font.family':FontProperties(fname='/System/Library/Fonts/Supplemental/Arial Unicode.ttf').get_name(),'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    styles=[('expanded58_dpo','采样负例58对','#2D5278'),('deployment53_dpo','部署负例53对','#B4872A')]
    def export(fig,name):
        for ext in ['png','svg']:
            p=REPORT/f'deployment-{name}.{ext}';fig.savefig(p,dpi=150);figures.append(item(p))
        plt.close(fig)
    fig,axes=plt.subplots(2,3,figsize=(14,8),layout='constrained')
    for ri,(split,label) in enumerate([('dev200','开发200条'),('regression300','已暴露回归300条')]):
        data=summary['splits'][split]
        for ci,metric in enumerate(['COMET','BLEU','chrF']):
            ax=axes[ri,ci]
            for i,(key,text,color) in enumerate(styles):
                value=data['metrics'][metric][key]
                if value is not None:
                    ax.plot(i,value,'o',color=color,markersize=8);ax.annotate(f'{value:.5f}' if metric=='COMET' else f'{value:.3f}',(i,value),xytext=(0,10),textcoords='offset points',ha='center')
            ax.axhline(data['comparisons'][metric]['DeepSeek10_mean'],color='#555',linestyle='--',label='DeepSeek十轮均值')
            if data['metrics'][metric]['G_parent'] is not None:ax.axhline(data['metrics'][metric]['G_parent'],color='#888',linestyle=':',label='冻结G750起点')
            ax.set_xticks([0,1],[s[1] for s in styles]);ax.set_xlim(-.5,1.5);ax.margins(y=.3);ax.set_title(label+' · '+metric);ax.grid(axis='y',alpha=.18);ax.legend(fontsize=8)
    fig.suptitle('采样58对与部署53对，同G750／LR1e-6／44更新\n分数轴放大，面板标尺不同',fontsize=13);export(fig,'scores')
    contrasts=[('deployment53_dpo_minus_expanded58_dpo','53对减58对'),('deployment53_dpo_minus_G_parent','53对减G750'),('deployment53_dpo_minus_DeepSeek10','53对减DeepSeek')]
    fig,axes=plt.subplots(2,2,figsize=(12,7),layout='constrained')
    for ri,(split,label) in enumerate([('dev200','开发200条'),('regression300','已暴露回归300条')]):
        for ci,metric in enumerate(['COMET','BLEU']):
            ax=axes[ri,ci]
            for i,(key,text) in enumerate(contrasts):
                value=summary['splits'][split]['comparisons'][metric]['pairs'][key]
                if value['ci95'] is not None:ax.hlines(2-i,*value['ci95'],color='#2D5278');ax.plot(value['delta'],2-i,'o',color='#B4872A')
            names=[s[1] for s in contrasts]
            if split=='regression300' and metric=='COMET':names[1]='53对减G750（无法全文评分）'
            ax.axvline(0,color='#777',linestyle='--');ax.set_yticks([2,1,0],names);ax.set_ylim(-.5,2.5);ax.set_title(label);ax.set_xlabel(metric+'差值及95%描述区间');ax.grid(axis='x',alpha=.18)
            ax.xaxis.set_major_locator(MaxNLocator(5))
            if metric=='COMET':ax.xaxis.set_major_formatter(FormatStrFormatter('%.3f'))
    fig.suptitle('分组配对重采样2000次，DeepSeek包含轮次波动\n开发与回归已多次暴露，不是新独立确认',fontsize=13);export(fig,'intervals')
    fig,axes=plt.subplots(3,2,figsize=(12,10),layout='constrained')
    newrun=ROOT/cfg['arms']['dpo']['run'];oldrun=ROOT/cfg['paired_control']['run']
    for run,label,color in [(oldrun,'采样负例58对','#2D5278'),(newrun,'部署负例53对','#B4872A')]:
        steps=read_jsonl(run/'logs/train_steps.jsonl');sources.append(item(run/'logs/train_steps.jsonl'))
        x=[r['step'] for r in steps];loss=np.array([r['loss'] for r in steps])
        axes[0,0].plot(x,loss,color=color,alpha=.2,linewidth=.6);axes[0,0].plot(x,[np.mean(loss[max(0,i-8):i+1]) for i in range(44)],color=color,label=label)
        paths=[run/f'outputs/valid_step_{n:04}.json' for n in [0,22,44]];sources += [item(p) for p in paths]
        axes[0,1].plot([0,22,44],[read(p)['loss'] for p in paths],color=color,marker='o',label=label)
        axes[1,0].plot(x,[r['gradient_norm_before_clip'] for r in steps],color=color,label=label)
        axes[1,1].plot(x,np.cumsum([r['seconds'] for r in steps]),color=color,label=label)
        axes[2,0].plot(x,np.cumsum([r['chosen_tokens'] for r in steps]),color=color,label=label)
    steps=read_jsonl(newrun/'logs/train_steps.jsonl');axes[2,1].plot([r['step'] for r in steps],[r['peak_metal_gb']*1e9/(1024**3) for r in steps],color='#B4872A',label='新组累计峰值，含技术探针')
    axes[2,1].set_ylim(0,49);axes[2,1].axhline(48,color='#777',linestyle=':',label='物理48GiB')
    titles=['DPO损失原始值与9步均值','完整200条原生验证loss','裁剪前梯度范数','更新及分项诊断累计秒','累计原译监督token','累计Metal峰值 GiB']
    for ax,title in zip(axes.flat,titles):ax.set_title(title);ax.set_xlabel('Adam更新步');ax.grid(alpha=.18);ax.legend(fontsize=8)
    fig.suptitle('固定44步终点，22步只诊断\n数据、token和曝光频率不同；计时含目标诊断，不含启动和验证',fontsize=13);export(fig,'training')
    save(REPORT/'figure-source-manifest.json',{'status':'CREATED_AWAITING_VISUAL_INSPECTION','sources':sources,'figures':figures,'scope':'full44 updates; full200/300 outputs; raw curves and9-step summaries; Metal source decimalGB converted toGiB;zero-based0to49;physical48GiB','generator':item(ROOT/'scripts/plot_deployment_errors_20261008.py')},exclusive=False)

if __name__=='__main__':main()
