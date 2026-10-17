"""Standalone scientific figures from the audited literal-weight experiment."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from literal_weight_support_20260928 import ROOT, REPORT, PROTOCOL, read, read_jsonl, item, save


def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    cfg, summary = read(PROTOCOL), read(REPORT/'summary.json')
    font='/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
    plt.rcParams.update({'font.family':FontProperties(fname=font).get_name(),'font.size':10,
                         'axes.spines.top':False,'axes.spines.right':False})
    styles=[('uniform','普通损失','#2D5278','o'),('weighted','片段加权','#B4872A','s')]
    sources=[item(PROTOCOL),item(REPORT/'summary.json')]
    figures=[]
    def export(fig,name):
        for ext in ['png','svg']:
            p=REPORT/f'literal-weight-{name}.{ext}';fig.savefig(p,dpi=160);figures.append(item(p))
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
            a.set_xticks([0,1],['普通损失','片段加权']);a.set_xlim(-.5,1.5);a.margins(y=.2)
            a.set_title(title+' · '+metric);a.grid(axis='y',alpha=.18);a.legend(fontsize=8)
    fig.suptitle('同数据、同256次更新的损失函数对照\n全量COMET、BLEU与chrF；分数坐标放大显示实际差异，开发/回归各自标尺',fontsize=13)
    export(fig,'scores')
    fig,axes=plt.subplots(2,2,figsize=(12,7),layout='constrained')
    for ri,(split,title) in enumerate([('dev200','开发200条'),('regression300','已曝光回归300条')]):
        for ci,metric in enumerate(['COMET','BLEU']):
            a=axes[ri,ci]
            pairs=[('weighted_minus_uniform','加权减普通','#B4872A'),('weighted_minus_DeepSeek10','加权减DeepSeek','#B4872A'),('uniform_minus_DeepSeek10','普通减DeepSeek','#2D5278')]
            for i,(key,label,color) in enumerate(pairs):
                v=summary['splits'][split]['comparisons'][metric]['pairs'][key]
                if v['ci95'] is not None:
                    a.hlines(2-i,*v['ci95'],color=color);a.plot(v['delta'],2-i,'o',color=color)
                else:a.text(0,2-i,'不可计算',va='center')
            a.axvline(0,color='#555555',linestyle='--');a.set_yticks([2,1,0],[p[1] for p in pairs]);a.set_ylim(-.5,2.5)
            a.set_title(title);a.set_xlabel(metric+'差值及95%描述性区间');a.grid(axis='x',alpha=.18)
    fig.suptitle('文本组配对重采样2000次，DeepSeek比较含API轮次波动\n开发与回归均已用于探索，区间不构成新的独立确认',fontsize=13)
    export(fig,'intervals')
    fig,axes=plt.subplots(2,2,figsize=(12,7.5),layout='constrained')
    for arm,label,color,marker in styles:
        run=ROOT/cfg['arms'][arm]['run'];logs=read_jsonl(run/'logs/train_steps.jsonl');assert len(logs)==256
        sources.append(item(run/'logs/train_steps.jsonl'));x=[r['step'] for r in logs]
        loss=np.array([r['loss'] for r in logs]);den=np.array([r['loss_weight_sum'] for r in logs])
        smooth=[np.average(loss[max(0,i-31):i+1],weights=den[max(0,i-31):i+1]) for i in range(256)]
        axes[0,0].plot(x,loss,color=color,alpha=.12,linewidth=.7);axes[0,0].plot(x,smooth,color=color,label=label)
        paths=[run/f'outputs/valid_step_{s:04}.json' for s in [0,128,256]];sources.extend(item(p) for p in paths)
        axes[0,1].plot([0,128,256],[read(p)['loss'] for p in paths],color=color,marker=marker,label=label)
        axes[1,0].plot(x,[r['gradient_norm_before_clip'] for r in logs],color=color,label=label)
        axes[1,1].plot(x,[r['peak_metal_gb'] for r in logs],color=color,label=label)
    for a,title,unit in [(axes[0,0],'训练目标：原值与32步损失权重均值','目标值（两组定义不同）'),
                         (axes[0,1],'相同普通交叉熵的全200条验证loss','交叉熵'),
                         (axes[1,0],'裁剪前梯度范数','范数'),(axes[1,1],'累计Metal内存峰值','十进制GB')]:
        a.set_title(title);a.set_xlabel('回放更新步数');a.set_ylabel(unit);a.grid(axis='y',alpha=.18);a.legend(fontsize=8)
    axes[0,1].set_xticks([0,128,256])
    fig.suptitle('完整256步训练记录，每组8732个监督token\n训练目标定义不同，不能以加权loss更低判断质量；验证loss定义完全相同',fontsize=13)
    export(fig,'training')
    save(REPORT/'figure-source.json',{'sources':sources,'font':font,'figures':figures,'visual_review':'PENDING'},exclusive=True)


if __name__=='__main__':main()
