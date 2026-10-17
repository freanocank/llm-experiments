from pathlib import Path
import json, hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import MaxNLocator
import numpy as np
Q=Path(__file__).resolve().parents[1]/'reports/precision-free-generation-20261009'
p=Q/'decision-after-review.json';d=json.loads(p.read_text());a=d['conditions']
plt.rcParams.update({'font.family':FontProperties(fname='/System/Library/Fonts/Supplemental/Arial Unicode.ttf').get_name(),'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(1,3,figsize=(15,5),layout='constrained')
labels=['原生/1缓存','原生/0','FP32/0','FP32/1'];values=[r['changed_fulltexts_vs_cached'] for r in a]
axes[0].bar(labels,values,color='#2D5278');axes[0].set_ylim(0,27);axes[0].set_title('27条中完整译文发生变化的数量\n改变不等于改善')
for i,v in enumerate(values):axes[0].text(i,v+.5,str(v),ha='center')
x=np.arange(3);axes[1].bar(x-.17,[r['new_target_repairs_of5'] for r in a[1:]],width=.34,color='#2D5278',label='5个目标中局部新修复')
axes[1].bar(x+.17,[r['controls_regressed_of3'] for r in a[1:]],width=.34,color='#B26A3A',label='3个控制中新增退化')
axes[1].set_xticks(x,labels[1:]);axes[1].set_ylim(0,5);axes[1].set_title('全部替代设置未过筛选\n助手全文复核，非人工金标');axes[1].legend(fontsize=8)
axes[2].bar(labels[1:],[r['peak_GiB'] for r in a[1:]],color='#528477');axes[2].set_ylim(0,48);axes[2].set_title('三个新生成进程实际Metal峰值\n48GiB物理内存参照，不含旧缓存运行')
for i,r in enumerate(a[1:]):axes[2].text(i,r['peak_GiB']+.8,f"{r['peak_GiB']:.3f}",ha='center')
axes[2].set_ylabel('GiB')
for ax in axes:ax.yaxis.set_major_locator(MaxNLocator(integer=True));ax.grid(axis='y',alpha=.15)
fig.suptitle('同一冻结未晋级末点 · 81新输出＋27缓存 · 全文EOS\n三个替代设置漏狼被熊阻止及祭司字段；零训练更新／COMET／API',fontsize=13)
files=[]
for ext in ['png','svg']:
 out=Q/('precision-free-results.'+ext);assert not out.exists();fig.savefig(out,dpi=160);files.append({'path':str(out),'sha256':hashlib.sha256(out.read_bytes()).hexdigest()})
plt.close(fig)
(Q/'figure-source-manifest.json').write_text(json.dumps({'status':'CREATED_AWAITING_VISUAL','source':{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()},'figures':files},ensure_ascii=False,indent=2)+'\n')
