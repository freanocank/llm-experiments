"""Export a research figure of test differences and their preregistered intervals."""
import json
import hashlib
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'reports/independent-test300-20260927'

def main():
    source=REPORT/'summary.json';summary=json.loads(source.read_text())
    audit=json.loads((REPORT/'independent-audit.json').read_text())
    assert audit['status']=='PASS'
    assert next(x['sha256'] for x in audit['files'] if x['path']==str(source))==hashlib.sha256(source.read_bytes()).hexdigest()
    font=FontProperties(fname='/System/Library/Fonts/Supplemental/Arial Unicode.ttf')
    plt.rcParams.update({'font.family':font.get_name(),'axes.unicode_minus':False,'font.size':11,
        'axes.edgecolor':'#7B8693','axes.labelcolor':'#293647','text.color':'#293647','xtick.color':'#293647','ytick.color':'#293647',
        'figure.facecolor':'white','savefig.facecolor':'white'})
    fig,axes=plt.subplots(1,3,figsize=(13.4,5.8),sharey=True)
    labels=['GRPO 种子42','GRPO 种子43','GRPO 种子44','三GRPO均值']
    provenance=[]
    for ax,metric in zip(axes,('COMET','BLEU','chrF')):
        comparison=summary['comparisons'][metric]
        values=[]
        for system in ('G_seed42','G_seed43','G_seed44'):
            d=comparison['each_GRPO_vs_DeepSeek_mean'][system]
            values.append((d['delta'],*(d['descriptive_ci95'] or (None,None))))
        values.append((comparison['delta'],*(comparison['paired_group_plus_repeat_ci95'] or (None,None))))
        for i,(estimate,low,high) in enumerate(values):
            y=3-i;color='#2D5278' if i<3 else '#A97720'
            if estimate is None:
                ax.text(.02,y,'无法完整评分',transform=ax.get_yaxis_transform(),va='center',color='#6B717A',fontsize=10)
                provenance.append({'system':labels[i],'metric':metric,'delta':None,'low95':None,'high95':None})
                continue
            ax.plot([low,high],[y,y],color=color,lw=1.7)
            ax.plot(estimate,y,marker='o' if i<3 else 'D',markersize=6.5,color=color)
            ax.plot([low,low],[y-.06,y+.06],color=color,lw=1.2)
            ax.plot([high,high],[y-.06,y+.06],color=color,lw=1.2)
            ax.annotate(f'{estimate:+.5f}' if metric=='COMET' else f'{estimate:+.3f}',(estimate,y),
                xytext=(0,10),textcoords='offset points',ha='center',fontsize=10)
            provenance.append({'system':labels[i],'metric':metric,'delta':estimate,'low95':low,'high95':high})
        observed=[v for v in values if v[0] is not None]
        lo=min([0]+[v[1] for v in observed]);hi=max([0]+[v[2] for v in observed]);pad=(hi-lo)*.15 or .01
        ax.set_xlim(lo-pad,hi+pad);ax.set_ylim(-.5,3.65)
        ax.axvline(0,color='#727B87',ls='--',lw=1,zorder=0)
        ax.set_title(metric,loc='left',fontsize=13,pad=15)
        ax.set_xlabel('相对 DeepSeek 十轮均值的差值',labelpad=12)
        ax.set_yticks([3,2,1,0],labels)
        ax.spines[['top','right']].set_visible(False)
        ax.grid(axis='x',color='#E5E9EF',lw=.6)
    fig.suptitle('独立测试：固定 GRPO 模型与 DeepSeek 的差异',x=.03,ha='left',fontsize=17,y=.98)
    fig.text(.03,.90,'300条真实文本 · 23个文本组 · 候选事先固定 · COMET主比较因超容量无法完整计算',fontsize=11)
    fig.text(.03,.095,'横线：配对文本组及API轮次重采样的95%区间，2000次；零线表示与DeepSeek均值相同。',fontsize=10)
    fig.text(.03,.055,'BLEU/chrF保留全部输出；COMET只报完整系统，未丢掉坏样本计算均值。人工质量评价尚未完成。',fontsize=10)
    fig.subplots_adjust(left=.145,right=.985,top=.80,bottom=.25,wspace=.23)
    png=REPORT/'independent-test-differences.png';svg=REPORT/'independent-test-differences.svg'
    fig.savefig(png,dpi=160);fig.savefig(svg);plt.close(fig)
    (REPORT/'figure-source.json').write_text(json.dumps({'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'rows':provenance,'font':str(font.get_file()),'png_sha256':hashlib.sha256(png.read_bytes()).hexdigest(),
        'svg_sha256':hashlib.sha256(svg.read_bytes()).hexdigest()},ensure_ascii=False,indent=2)+'\n')
    print(png)

if __name__=='__main__':main()
