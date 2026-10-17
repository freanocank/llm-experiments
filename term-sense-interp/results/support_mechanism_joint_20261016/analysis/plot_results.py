"""Standalone research figure from verified JSON artifacts; no inference."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
first=json.loads((ROOT/'results/support_mechanism_20261016/analysis/summary.json').read_text())
scan=json.loads((ROOT/'results/support_mechanism_scan_20261016/analysis/summary.json').read_text())
joint=json.loads((HERE/'analysis/summary.json').read_text())
plt.rcParams.update({'font.family':'PingFang SC','axes.unicode_minus':False,'svg.fonttype':'none',
                     'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(2,2,figsize=(13,9.4),layout='constrained')
teal='#137c78'
rust='#b35b40'
blue='#456b9e'


def style(ax,title):
    ax.set_title(title,loc='left',fontweight='bold',pad=12)
    ax.axhline(0,color='#555555',lw=.8)
    ax.grid(axis='y',alpha=.15)
    ax.set_ylabel('首步候选差值：辅助 − 支持')


ax=axes[0,0]
selected=['0000','1000','0100','0010','0001','1111']
by_mask={r['mask']:r for r in first['factorial']}
values=[by_mask[m]['margin'] for m in selected]
ax.bar(range(6),values,color=[teal if by_mask[m]['first_line']=='辅助' else rust for m in selected],width=.64)
ax.set_xticks(range(6),['全日常','仅heal','仅cooldown','仅mana','仅armor','四组全换'],rotation=12)
for i,(m,v) in enumerate(zip(selected,values)):
    ax.text(i,v+(.2 if v>=0 else -.45),f"{v:+.3f}\n{by_mask[m]['first_line']}",ha='center',va='bottom' if v>=0 else 'top',fontsize=9)
ax.set_ylim(-6.9,3.4)
style(ax,'A  哪组示例改变译词？')

ax=axes[0,1]
for component,label,color in [('attn','注意力输出',blue),('mlp','MLP输出',teal)]:
    data=sorted([r for r in scan['all_sites'] if r['component']==component],key=lambda r:r['block'])
    ax.plot([r['block'] for r in data],[r['forward_margin'] for r in data],label=label,color=color,marker='.',ms=4)
ax.axhline(-4.875,color=rust,lw=.9,ls='--',label='日常示例基线')
ax.set_xlabel('模块所在block（1起算）')
ax.set_xticks([1,7,14,21,28])
ax.legend(loc='lower left',fontsize=9)
style(ax,'B  单独正向替换56个模块：首词均仍为“支持”')

ax=axes[1,0]
data=sorted([r for r in scan['all_sites'] if r['component']=='resid'],key=lambda r:r['block'])
ax.plot([r['block'] for r in data],[r['forward_margin'] for r in data],label='均衡状态 → 日常输入',color=teal,marker='.')
ax.plot([r['block'] for r in data],[r['reverse_margin'] for r in data],label='日常状态 → 均衡输入',color=rust,marker='.')
ax.axvspan(21.5,25.5,color=teal,alpha=.07)
ax.text(.49,.94,'22–25层正向首词为辅助',transform=ax.transAxes,fontsize=9,color=teal)
ax.set_xlabel('整层状态替换位置（block）')
ax.set_xticks([1,7,14,20,22,25])
ax.legend(loc='lower left',fontsize=9)
style(ax,'C  替换整层状态：两个方向并不对称')

ax=axes[1,1]
by_mask={r['mask']:r for r in joint['all_combinations']}
selected=['0000','0001','0101','1101','0111','1111']
labels=['无替换','24 MLP','23、24 MLP','两处MLP\n+23注意力','两处MLP\n+24注意力','四处全换']
values=[by_mask[m]['forward_margin'] for m in selected]
ax.bar(range(6),values,color=[teal if by_mask[m]['forward_first_line']=='辅助' else rust for m in selected],width=.64)
ax.set_xticks(range(6),labels,rotation=8)
for i,(m,v) in enumerate(zip(selected,values)):
    ax.text(i,v+(.15 if v>=0 else -.28),f"{v:+.3f}\n{by_mask[m]['forward_first_line']}",ha='center',va='bottom' if v>=0 else 'top',fontsize=9)
ax.set_ylim(-6.5,2.0)
style(ax,'D  所选四处的联合替换：两种三处组合改变首词')
fig.suptitle('support 机制追查：从示例组合到局部因果干预',fontsize=17,fontweight='bold')
fig.supxlabel('Qwen2.5-7B Base · 同一主句 · prefill末尾位置 · BF16 · 最多8 token\n差值仅比较两个候选；完整矩阵及第三候选输出见研究报告。',fontsize=10)
fig.savefig(HERE/'analysis/support_mechanism_overview.png',dpi=190)
fig.savefig(HERE/'analysis/support_mechanism_overview.svg')
print('Saved PNG and SVG')
