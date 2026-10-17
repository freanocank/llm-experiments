"""用已复核表作图；数据不重新筛选。PNG用于阅读，SVG用于博客排版。"""
from pathlib import Path
import csv,json,hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
P=Path(__file__).resolve().parent; F=P/'figures';F.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'PingFang SC','font.size':11,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#30343b','text.color':'#20252b','axes.edgecolor':'#9299a0','grid.color':'#e2e6ea','grid.linewidth':.7,'figure.facecolor':'white','savefig.facecolor':'white','svg.fonttype':'path'})
BLUE='#215d96';GOLD='#b16f10';OLIVE='#657c35';PINK='#ac467a';GREY='#66717f'
def read(name): return list(csv.DictReader((P/name).open()))
def select(rs,**kw): return sorted([r for r in rs if all(r[k]==str(v) for k,v in kw.items())],key=lambda r:int(r['completed_blocks']))
def line(ax,rs,color,label,style='-',marker='o',band=True):
 x=[int(r['completed_blocks']) for r in rs]; y=[float(r['mean']) for r in rs]
 ax.plot(x,y,label=label,color=color,ls=style,marker=marker,ms=3.3,lw=1.7)
 if band:ax.fill_between(x,[float(r['ci_low']) for r in rs],[float(r['ci_high']) for r in rs],color=color,alpha=.1)
 return x,y
def setup(ax,depth,ticks):
 ax.axhline(0,color='#59636e',lw=.9);ax.grid(axis='y');ax.set_axisbelow(True);ax.set_xlim(.5,depth+.5);ax.set_xticks(ticks);ax.set_xlabel('已完成的 Transformer block 数')
manifest=[]
def save(fig,stem,tables,caption):
 fig.savefig(F/(stem+'.png'),dpi=160);fig.savefig(F/(stem+'.svg'));plt.close(fig)
 manifest.append(dict(figure=stem,source_tables=[{'path':t,'sha256':hashlib.sha256((P/t).read_bytes()).hexdigest()} for t in tables],caption=caption,series_unit='paired term within model',bootstrap='5000; 95% pointwise percentile; not population/generalization interval'))

cs=read('lens_conditions.csv');ds=read('lens_contrasts.csv')
fig,axs=plt.subplots(2,2,figsize=(12.8,8.5));fig.subplots_adjust(left=.08,right=.97,bottom=.14,top=.87,hspace=.4,wspace=.23)
fig.suptitle('语境在逐层读数中留下怎样的差异？',fontsize=19,y=.97)
fig.text(.08,.915,'Qwen2.5 基础模型｜216个同词配对｜提示末尾准备回答的位置｜候选首 token 的 logit 差',fontsize=10.5,color=GREY)
for col,(model,name,depth,ticks) in enumerate([('7b','7B',28,[1,7,14,21,28]),('14b','14B',48,[1,12,24,36,48])]):
 ax=axs[0,col]
 line(ax,select(cs,model=model,condition='cond1_default'),GOLD,'日常语境','--','s')
 line(ax,select(cs,model=model,condition='cond2_gaming'),BLUE,'游戏语境')
 setup(ax,depth,ticks);ax.set_title(name+'：两个条件各自的读数',loc='left');ax.set_ylabel('游戏候选分数 − 日常候选分数');ax.legend(frameon=False,fontsize=10,loc='lower left')
 ax=axs[1,col]
 line(ax,select(ds,model=model,comparison='context'),BLUE,'游戏句 − 日常句')
 line(ax,select(ds,model=model,comparison='frame'),GOLD,'同句：游戏框架 − 日常框架','--','s')
 setup(ax,depth,ticks);ax.set_title(name+'：按词计算条件差',loc='left');ax.set_ylabel('读数变化');ax.legend(frameon=False,fontsize=10,loc='upper left')
fig.text(.08,.04,'阴影：按词重抽样的95%逐点区间；未校正多层比较，不用于判定“知识首次出现在哪层”。\n点为实测采样层；连线辅助阅读。两种模型的层数和纵轴范围不同，幅度不代表能力排名。',fontsize=9.5,color=GREY)
save(fig,'01_layer_readouts',['lens_conditions.csv','lens_contrasts.csv'],'各自读数及同词条件差，全部已采样层；阴影为按词重抽样95%逐点区间。')

ps=read('patch_modes.csv');ct=read('patch_contrasts.csv')
fig,axs=plt.subplots(1,2,figsize=(12.8,6));fig.subplots_adjust(left=.08,right=.97,bottom=.25,top=.74,wspace=.2)
fig.suptitle('替换内部状态后，最终候选分数怎样改变？',fontsize=19,y=.97)
fig.text(.08,.90,'来源：同词游戏语境 → 目标：同词日常语境；在准备回答的位置替换，随后完成模型计算',fontsize=10.5,color=GREY)
styles=[('term_src',BLUE,'同词游戏状态','-','o'),('term_rand_delta',GOLD,'等距离随机','--','s'),('term_donor_delta',OLIVE,'等距离跨术语','-.','^'),('term_self',GREY,'自替换',':','x'),('term_zero',PINK,'置零（距离不匹配）','--','d')]
for ax,model,name in zip(axs,['15b','7b'],['1.5B','7B']):
 for m,color,label,ls,marker in styles:line(ax,select(ps,model=model,mode=m),color,label,ls,marker,band=False)
 setup(ax,28,[1,5,9,13,17,21,25,28]);ax.set_ylim(-.65,11.3);ax.set_title(name+'｜216词',loc='left');ax.set_ylabel('干预后 − 原始输出的候选分数差')
handles,labels=axs[0].get_legend_handles_labels();fig.legend(handles,labels,loc='upper center',bbox_to_anchor=(.51,.84),ncol=5,frameon=False,fontsize=9.5)
fig.text(.08,.09,'两模型均28个block。只绘全部7个有效采样点，末层干预已排除。\n置零用于观察破坏性干预；它的变化更大，不表示语义作用更强。主图显示均值，逐词数据和区间另存表。',fontsize=10,color=GREY)
save(fig,'02_patch_all_controls',['patch_modes.csv'],'五类对照完整呈现；置零非距离匹配，不能按大小解释语义强弱。')

fig,axs=plt.subplots(1,2,figsize=(12.8,6));fig.subplots_adjust(left=.08,right=.97,bottom=.24,top=.81,wspace=.23)
fig.suptitle('同词状态是否比对照多带来一些影响？',fontsize=19,y=.97)
fig.text(.08,.89,'每个词先相减，再求平均｜216词｜同一目标、同一层、相近的实际位移长度',fontsize=10.5,color=GREY)
for ax,model,name in zip(axs,['15b','7b'],['1.5B','7B']):
 line(ax,select(ct,model=model,comparison='src_minus_random'),BLUE,'同词移植 − 随机对照')
 line(ax,select(ct,model=model,comparison='src_minus_donor'),GOLD,'同词移植 − 跨术语对照','--','s')
 setup(ax,28,[1,5,9,13,17,21,25,28]);ax.set_title(name,loc='left');ax.set_ylim(-.5,5.7);ax.set_ylabel('配对干预效果差');ax.legend(frameon=False,loc='upper left',fontsize=10)
fig.text(.08,.08,'阴影：按词重抽样的95%逐点区间；每词每层仅一个随机方向、每词仅一个跨术语供体。\n正差值支持在本设置下有额外影响，尚不能将其唯一归因于游戏义项知识。',fontsize=10,color=GREY)
save(fig,'03_patch_paired_contrasts',['patch_contrasts.csv'],'同词移植相对两类距离匹配对照的逐层配对差。')

rs=read('ace_case.csv');fig,axs=plt.subplots(1,2,figsize=(12.8,6));fig.subplots_adjust(left=.08,right=.97,bottom=.25,top=.78,wspace=.23)
fig.suptitle('真实例子 ace：中间读数偏正，是否就表示“知道”？',fontsize=18,y=.97)
fig.text(.08,.90,'候选：王牌／一人团灭｜例子沿用原导读；同时显示无语境、日常与游戏条件',fontsize=10.5,color=GREY)
for ax,model,name,depth,ticks in zip(axs,['7b','14b'],['7B','14B'],[28,48],[[1,7,14,21,28],[1,12,24,36,48]]):
 for c,color,label,ls,marker in [('cond0_noctx',GREY,'无语境',':','x'),('cond1_default',GOLD,'日常语境','--','s'),('cond2_gaming',BLUE,'游戏语境','-','o')]:
  q=select(rs,model=model,condition=c);ax.plot([int(r['completed_blocks']) for r in q],[float(r['margin']) for r in q],color=color,label=label,ls=ls,marker=marker,ms=3.2,lw=1.7)
 setup(ax,depth,ticks);ax.set_title(name,loc='left');ax.set_ylabel('游戏候选分数 − 日常候选分数');ax.legend(frameon=False,loc='lower left')
fig.text(.08,.08,'“中间曾偏正、最终偏负”的模式并非游戏条件独有；不能仅凭这一形状把个案判为“知道但没调用”。\n本图只有一个术语，用于读图教学；总体计数见 early_late_signs.csv。',fontsize=10,color=GREY)
save(fig,'04_ace_case',['ace_case.csv'],'预先使用过的ace教学个案，三条件曲线，不作为总体效应估计。')
(P/'figures_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print('4组图已生成：PNG + SVG，共8个文件；数据来源哈希见figures_manifest.json。')
