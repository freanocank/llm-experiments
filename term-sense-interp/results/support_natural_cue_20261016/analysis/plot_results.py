"""Publication-ready static plots from verified follow-up artifacts."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
def summary(name):
    return json.loads((ROOT/'results'/name/'analysis/summary.json').read_text())
paths=summary('support_input_paths_20261016')
med=summary('support_sentence_mediation_20261016')
cue=summary('support_cue_mediation_20261016')
natural=summary('support_natural_cue_20261016')
plt.rcParams.update({'font.family':'PingFang SC','font.size':10,'axes.unicode_minus':False,
                     'svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False})
colors={'辅助':'#147b76','支持':'#b05b42','支援':'#7761a1'}
fig,axes=plt.subplots(2,2,figsize=(14,10.5),layout='constrained')


def bars(ax,labels,values,tokens,title):
    ys=list(range(len(labels)))
    ax.barh(ys,values,color=[colors.get(t,'#666666') for t in tokens],height=.62)
    ax.set_yticks(ys,labels,fontsize=10)
    ax.invert_yaxis()
    ax.axvline(0,color='#555555',lw=.8)
    ax.grid(axis='x',alpha=.14)
    for y,v,t in zip(ys,values,tokens):
        ax.text(v+(.10 if v>=0 else -.10),y,f'{v:+.3f}  {t}',ha='left' if v>=0 else 'right',va='center',fontsize=9)
        if v==0:
            ax.plot(v,y,'o',color=colors.get(t,'#666666'),ms=4)
    ax.set_xlim(min(values)-1.8,max(values)+2.0)
    ax.set_xlabel('首步候选差值：辅助 − 支持')
    ax.set_title(title,loc='left',fontweight='bold',pad=12)


behavior={r['record_id']:r for r in paths['behavior']}
rows=[('日常示例 A · 177 token',-4.875,'支持'),('两组游戏示例 B · 177 token',.375,'辅助')]
for rid,label in [('behavior__target_player','增加player · 178 token'),
                  ('behavior__target_quickly','增加quickly · 178 token'),
                  ('behavior__format_cooldown_original','cooldown示例 · 178 token'),
                  ('behavior__length_natural_exactly','library自然扩写 · 178 token')]:
    r=behavior[rid]
    rows.append((label,r['margin'],r['first_token']))
bars(axes[0,0],[x[0] for x in rows],[x[1] for x in rows],[x[2] for x in rows],
     'A  等长输入：内容不同，选词不同')

trajectory={r['mask']:r for r in cue['trajectories']}
support_only=next(r for r in med['trajectories'] if r['mask']=='1000')
minimal=trajectory['1101']
rows=[('自然B',.375,'辅助'),('屏蔽示例→原句',-6.,'支持'),
      ('持续恢复support位置',support_only['rescue_B_margin'],support_only['rescue_B_token']),
      ('持续恢复roamed/mid/kills',minimal['rescue_B_margin'],minimal['rescue_B_token']),
      ('相同位置 · 等幅A方向',minimal['matched_A_margin'],minimal['matched_A_token']),
      ('相同位置 · 随机方向',minimal['random_margin'],minimal['random_token'])]
bars(axes[0,1],[x[0] for x in rows],[x[1] for x in rows],[x[2] for x in rows],
     'B  屏蔽背景下恢复语境词状态（持续28层）')

ax=axes[1,0]
layers=natural['all_layers']
x=[r['block'] for r in layers]
ax.fill_between(x,[r['random_min_margin'] for r in layers],[r['random_max_margin'] for r in layers],
                color='#bbbbbb',alpha=.45,label='每层四个等幅随机方向的范围')
ax.plot(x,[r['random_mean_margin'] for r in layers],color='#777777',lw=1,label='四个随机方向平均值')
ax.plot(x,[r['reverse_margin'] for r in layers],color='#b05b42',lw=1.8,label='自然B换入A的语境词状态')
for r in layers:
    ax.plot(r['block'],r['reverse_margin'],'o',ms=4,color=colors.get(r['reverse_token'],'#333333'))
ax.axhline(.375,color='#147b76',ls='--',lw=.9,label='自然B基线')
ax.axhline(0,color='#555555',lw=.8)
ax.set_xlim(.5,28.5)
ax.set_ylim(-.85,.82)
ax.set_xticks([1,6,10,14,19,23,28])
ax.set_xlabel('在该block输出后，仅交换四个语境词位置')
ax.set_ylabel('首步候选差值：辅助 − 支持')
ax.grid(alpha=.14)
ax.set_title('C  自然输入：13个层位首词变为“支持”',loc='left',fontweight='bold',pad=12)
ax.legend(loc='lower right',fontsize=8.5)

labels=['仅roamed','仅mid','仅kills','roamed + mid','roamed + kills','mid + kills',
        'roamed + mid + kills','再加two（完整语境词组）']
masks=['1000','0100','0001','1100','1001','0101','1101','1111']
rows=[trajectory[m] for m in masks]
bars(axes[1,1],labels,[r['rescue_B_margin'] for r in rows],[r['rescue_B_token'] for r in rows],
     'D  持续回放的词组组合：保留第三候选“支援”')
fig.suptitle('support：从前置示例到原句位置状态，再到译词选择',fontsize=17,fontweight='bold')
fig.supxlabel('Qwen2.5-7B Base · 主例与对照固定 · BF16 · 首token为主\n这些是指定干预的结果；分差不是准确率，0分差时贪心仍可能选择“支持”。',fontsize=10)
fig.savefig(HERE/'analysis/causal_path_overview.png',dpi=185)
fig.savefig(HERE/'analysis/causal_path_overview.svg')
print('Saved PNG and SVG')
