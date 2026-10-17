from pathlib import Path
import json, math, hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

q=Path(__file__).resolve().parent
d=json.loads((q/'summary.json').read_text());a=json.loads((q/'independent-audit.json').read_text())
assert a['status']=='PASS' and hashlib.sha256((q/'summary.json').read_bytes()).hexdigest()==a['summary']['sha256']
font='/System/Library/Fonts/STHeiti Light.ttc'
if Path(font).exists():
 font_manager.fontManager.addfont(font);plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
plt.rcParams.update({'axes.unicode_minus':False,'font.size':11,'axes.spines.top':False,'axes.spines.right':False})
models=['G750','uniform61','priority61','span61'];labels=['G750','普通61','重复61','局部61'];colors=['#788492','#2D5278','#B4872A','#447866']
idx=[0,1,3,4,5,6];names=['求见方向','狼熊正确对照','动态句后句号','印章工具','凡人（分词差异）','靠岸许可']
fig,axs=plt.subplots(1,2,figsize=(15,6),gridspec_kw={'width_ratios':[1.35,1]})
for j,m in enumerate(models):
 vals=[d['rows'][i]['models'][m]['primary']['project_minus_deployment_logp'] for i in idx]
 axs[0].scatter(vals,np.arange(6)+(j-1.5)*.12,label=labels[j],c=colors[j],s=40)
axs[0].set_yticks(range(6),names);axs[0].invert_yaxis();axs[0].axvline(0,color='#999999',lw=.8);axs[0].set_xlim(-13.5,.5)
axs[0].set_xlabel('项目候选首token logp − 实际候选首token logp');axs[0].set_title('指定分词路径，不是语义正确率',loc='left',pad=16)
axs[0].legend(ncol=2,loc='lower right',frameon=False);axs[0].grid(axis='x',alpha=.16)
r=d['rows'][3];x=np.arange(4)
for arm,delta,color,label in [('deployment',-.17,'#B4872A','已经'),('project',.17,'#2D5278','。')]:
 vals=[math.exp(r['models'][m]['primary'][arm]['logp'])*100 for m in models]
 bars=axs[1].bar(x+delta,vals,width=.32,color=color,label=label)
 axs[1].bar_label(bars,labels=[f'{v:.2f}%' for v in vals],padding=4,fontsize=9)
axs[1].set_xticks(x,labels);axs[1].set_ylim(0,25);axs[1].set_ylabel('全词表softmax概率（%）');axs[1].set_title('动态完整句后：句号仍非首选',loc='left',pad=16);axs[1].legend(frameon=False)
fig.text(.04,.05,'两项同字控制保留在表中，不计胜率。狼熊两种表达均正确。凡人首token比较“的人类”与“的”。',fontsize=11)
fig.text(.04,.015,'8条训练侧诊断；4冻结模型；同一实际前缀；56独立输入；无参数更新、无新译文或质量评分。',fontsize=10,color='#555555')
fig.tight_layout(rect=[0,.09,1,1]);fig.savefig(q/'diagnostic-figure.png',dpi=160);fig.savefig(q/'diagnostic-figure.pdf');plt.close(fig)
print('SAVED_SOURCE_CHECKED_FIGURES')
