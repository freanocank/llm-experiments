"""Export publication figures from verified token counts, keeping caps visible."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt, font_manager
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]


def main():
    validation = json.loads((ROOT/'experiment/validation.json').read_text())
    assert validation['status'] == 'PASS'
    rows = json.loads((ROOT/'experiment/metrics.json').read_text())['metrics']
    font_path = '/System/Library/Fonts/Hiragino Sans GB.ttc'
    font_manager.fontManager.addfont(font_path)
    family = font_manager.FontProperties(fname=font_path).get_name()
    plt.rcParams.update({'font.family': family, 'font.size': 11, 'axes.unicode_minus': False,
        'svg.fonttype': 'none', 'axes.edgecolor': '#a8afb5', 'text.color': '#24313b',
        'axes.labelcolor': '#24313b', 'xtick.color': '#51616d', 'ytick.color': '#24313b'})
    variants=['qwen7b_base_plain','qwen7b_base_chat','qwen7b_instruct_plain','qwen7b_instruct_chat']
    names=['Base＋普通文本','Base＋聊天格式','Instruct＋普通文本','Instruct＋聊天格式']
    colors={0:'#345d80',1:'#b17e2f',8:'#697447'}
    for term in ['craft','support']:
        fig, ax = plt.subplots(figsize=(8.6,6.3), facecolor='white')
        fig.subplots_adjust(left=.26,right=.965,top=.77,bottom=.24)
        fig.text(.045,.945, f'{term}：减少示例后的生成长度', fontsize=18, weight='bold')
        fig.text(.045,.891, '每组从上到下为 0、1、8 组示例；每个条件一次贪心生成',fontsize=11,color='#51616d')
        source=[]
        for v,variant in enumerate(variants):
            for j,shots in enumerate([0,1,8]):
                r=next(r for r in rows if (r['term'],r['variant'],r['shots'])==(term,variant,shots))
                y=v*4+j
                n=r['generated_tokens']
                capped=r['stop']=='max_new_tokens'
                ax.barh(y,n,height=.66,color=colors[shots],edgecolor=colors[shots],linewidth=.5,zorder=3)
                if capped:
                    ax.plot(n,y,marker='>',markersize=6,color='#24313b',clip_on=False,zorder=5)
                ax.text(n+14,y,f'{n}'+('＊' if capped else ''),ha='left',va='center',fontsize=10)
                source.append({k:r[k] for k in ['record_id','shots','generated_tokens','stop']})
        ax.set_yticks([1,5,9,13],names)
        ax.tick_params(axis='y',length=0,pad=10)
        ax.set_ylim(15.0,-1)
        ax.set_xlim(0,1190)
        ax.set_xticks([0,256,512,768,1024])
        ax.set_xlabel('已生成词元数（含结束标记）',labelpad=10)
        ax.grid(axis='x',color='#e5e8eb',linewidth=.7,zorder=0)
        for side in ['top','right','left']:
            ax.spines[side].set_visible(False)
        legend=[Patch(facecolor=colors[s],label=f'{s} 组示例') for s in [0,1,8]]
        ax.legend(handles=legend,ncol=3,frameon=False,loc='lower left',bbox_to_anchor=(0,1.035),borderaxespad=0)
        fig.text(.045,.079,'＊达到 1024 词元上限，尚未自然结束；其余均生成了结束标记。',fontsize=10)
        fig.text(.045,.041,'上限后的行为未知。长度不是翻译质量分；每格只有一个案例结果。',fontsize=10,color='#51616d')
        base=ROOT/'figures'/f'{term}_shots'
        for ext in ['svg','png']:
            fig.savefig(base.with_suffix('.'+ext),dpi=180,facecolor='white')
        plt.close(fig)
        base.with_suffix('.data.json').write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n')
    print('Exported craft/support PNG, SVG and exact plotted rows.')


if __name__=='__main__':
    main()
