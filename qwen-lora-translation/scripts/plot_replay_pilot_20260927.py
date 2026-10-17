"""Standalone full-run plots for the completed paired replay experiment."""
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from replay_pilot_support_20260927 import *

def main():
    assert read(REPORT/'independent-audit.json')['status']=='PASS'
    c=read(PROTOCOL);summary=read(REPORT/'summary.json')
    font='/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
    plt.rcParams.update({'font.family':FontProperties(fname=font).get_name(),'axes.spines.top':False,'axes.spines.right':False,'font.size':10})
    fig,ax=plt.subplots(2,2,figsize=(12,7.2),layout='constrained')
    sources=[]
    for arm,label,color in [('random_matched','随机匹配回放','#2D5278'),('targeted','复杂变量回放','#B4872A')]:
        run=ROOT/c['arms'][arm]['run'];logs=read_jsonl(run/'logs/train_steps.jsonl');sources.append(item(run/'logs/train_steps.jsonl'))
        x=np.arange(1,257);loss=np.array([r['loss'] for r in logs]);tokens=np.array([r['supervised_tokens'] for r in logs])
        smoothed=np.array([np.sum(loss[max(0,i-31):i+1]*tokens[max(0,i-31):i+1])/np.sum(tokens[max(0,i-31):i+1]) for i in range(256)])
        ax[0,0].plot(x,smoothed,label=label,color=color)
        valid_files=[run/f'outputs/valid_step_{step:04}.json' for step in [0,128,256]]
        vals=[read(p)['loss'] for p in valid_files];sources.extend(item(p) for p in valid_files)
        ax[0,1].plot([0,128,256],vals,marker='o',label=label,color=color)
        ax[1,0].plot(x,[r['gradient_norm_before_clip'] for r in logs],alpha=.75,color=color,label=label)
        ax[1,1].plot(x,[r['peak_metal_gb'] for r in logs],color=color,label=label)
    for a,title,y in [(ax[0,0],'训练损失：最近32条，按监督token加权','交叉熵'),(ax[0,1],'原开发集200条验证损失','交叉熵'),(ax[1,0],'裁剪前梯度范数','范数'),(ax[1,1],'训练进程累计Metal内存峰值','十进制GB')]:
        a.set_title(title);a.set_xlabel('新增更新步');a.set_ylabel(y);a.legend(fontsize=9);a.grid(axis='y',alpha=.18)
    fig.suptitle('固定共同GRPO起点，256步回放；两组各13616监督token\n探索性修复，300条旧测试仅作回归',fontsize=13)
    for ext in ['png','svg']:fig.savefig(REPORT/f'replay-training-curves.{ext}',dpi=160)
    plt.close(fig)
    save(REPORT/'figure-source.json',{'files':sources,'summary':item(REPORT/'summary.json'),'formula':'trailing32 token-weighted mean; no dropped steps',
        'font':font,'figures':[item(REPORT/f'replay-training-curves.{ext}') for ext in ['png','svg']]},exclusive=True)
    print('Full 512 updates and six validation observations plotted.')

if __name__=='__main__':main()
