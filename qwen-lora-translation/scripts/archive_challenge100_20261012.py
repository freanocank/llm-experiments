"""Prepare archive-only views from frozen, independently audited challenge results."""
from pathlib import Path
from collections import Counter
import json, hashlib, datetime
ROOT=Path(__file__).resolve().parents[1]
Q=ROOT/'reports/challenge100-queue-20261012'
R=ROOT/'reports/challenge100-20261012'
def read(p):return json.loads(p.read_text())
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert all(read(Q/n)['status']=='PASS' for n in ['token-and-source-independent-audit.json','metrics-independent-audit.json'])
    s=read(R/'summary.json');rows=read(R/'comparison.local.json');api=read(ROOT/'runs/2026-10-12_challenge100_01/outputs/api-complete.json')
    ds=[f'DS_{i:02}' for i in range(1,11)]
    means=lambda x:sum(x['COMET'][k] for k in ds)/10
    notes={
      83:'负例：Seed44把“令召唤学派蒙受污名”改成“被视作魔法流派”，丢失污名关系；DS01保留该关系。',
      37:'负例：原文joins me为加入我；SFT/Seed44写加入我们，单数视角变复数。',
      1:'分数局限：威胁语义均保留，Seed44与参考主要差一个“的”；分差不能当严重错译。',
      75:'待游戏专家核实：Seed44用管理、DS01用行政；自动分差主要涉及项目机制术语，不能单凭字面判谁正确。',
      53:'混合例：SFT将游牧民族写成诺德人；Seed44改善范围但“落锤内游牧民族”不自然。专有背景未人工核定。',
      58:'有利例兼限制：Seed44“黏液怪”比DS01音译更接近项目“泥怪”，但不代表其用词已人工核准。',
      79:'分数局限：两种译文都正确表达停止唱歌能更快回家；约0.22 COMET分差不能解读为同等幅度的实际质量差。',
      62:'有利例：DS01把Module/Source-side context/Source text等英文提示标签及上下文带入输出；Seed44只输出译文并更接近项目地名。文风仍待人工评价。',
      67:'关键反例：Seed44虽COMET更高，却把ooze写成食人虫，stripped bones处理也有问题；项目参考本身遗漏一段解剖/捕猎描写。参考不是认证金标。',
      56:'项目术语例：Seed44沿用“利雅文/尼本”，DS01为“莱亚维因/尼本河”；体现项目一致性，非普遍语义能力证明。'
    }
    selected=[]
    for i in notes:
      x=next(x for x in rows if x['index']==i)
      selected.append({**x,'assistant_observation':notes[i],'selection':'Five largest and five smallest Seed44 minus DS10 mean COMET differences','semantic_review_scope':'Source, unchanged reference, base/SFT/Seed44/DS01 full texts actually read; not human gold and not all DS10 read'})
    write(R/'selected-case-review.json',{'status':'TEN_EXTREME_CASES_READ_ASSISTANT_OBSERVATIONS','human_gold_review':'NOT_RUN','all100_semantic_review':'NOT_RUN','rows':selected})
    metrics=['COMET','BLEU','chrF'];labels={'base':'原版4bit','sft':'纯SFT','seed44':'Seed44','DeepSeek_mean':'DeepSeek十轮均值'}
    summaryrows=[[labels[k],100]+[s['metrics'][m][k] if k!='DeepSeek_mean' else s['DeepSeek_ten_repeat_spread'][m]['mean'] for m in metrics] for k in labels]
    allrows=[]
    for x in rows:
      allrows.append([x['index'],x['segment_id'],x['source'],x['reference']]+[x['translations'][k] for k in ['base','sft','seed44']+ds]+[x['COMET']['seed44'],means(x),x['COMET']['seed44']-means(x),'','',json.dumps(x['format_review_flags'],ensure_ascii=False),x['module']])
    caserows=[[x['index'],x['key'],x['segment_id'],x['source'],x['reference']]+[x['translations'][k] for k in ['base','sft','seed44','DS_01']]+[x['COMET']['seed44'],means(x),x['assistant_observation'],'',''] for x in selected]
    sourcepaths=[R/'summary.json',R/'comparison.local.json',R/'selected-case-review.json',Q/'token-and-source-independent-audit.json',Q/'metrics-independent-audit.json',ROOT/'runs/2026-10-12_challenge100_01/outputs/api-complete.json']
    data={'sources':[{'path':str(p),'sha256':sha(p)} for p in sourcepaths], 'review_scope':'10 extreme cases only; human gold and all100 semantic review NOT RUN', 'manual_cells':220,
      'sheets':[
       {'name':'挑战集结果','title':'封存挑战集 · 100条最终评测','subtitle':'2026-10-12｜固定Seed44，40分组；13系统共1300译文，全量评分/独立审计通过；零训练更新。','headers':['系统','条目','COMET','BLEU','chrF'],'rows':summaryrows,'widths':[25,10,17,17,17],'formats':{'C':'0.00000','D':'0.00','E':'0.00'}},
       {'name':'挑战集100对照','title':'挑战集100条 · 各系统完整译文','subtitle':'来源：reports/challenge100-20261012/comparison.local.json；U/V为可填写人工评价，DeepSeek均值为逐条十轮COMET均值。完整token/原始API回包见run outputs。','headers':['序号','segment_id','英文原文','项目参考','原版','纯SFT','Seed44']+[f'DeepSeek {i:02}' for i in range(1,11)]+['Seed44 COMET','DS10 COMET均值','COMET差值','人工偏好','人工评价','规则待核候选（非人工错误）','文本模块'],'rows':allrows,'widths':[8,35]+[62]*15+[16,18,16,20,44,40,23],'formats':{'R':'0.000000','S':'0.000000','T':'+0.000000;-0.000000;0.000000'},'manual_columns':['U','V']},
       {'name':'挑战集案例','title':'挑战集 · 10个正反极端案例','subtitle':'按Seed44减DS10均值COMET最高/最低各5条选出。助手实际阅读原文/原译及四系统全文；观察不是人工金标，M/N留待评价。','headers':['序号','词条key','segment_id','英文原文','项目参考','原版','纯SFT','Seed44','DeepSeek第1轮','Seed44 COMET','DS10 COMET均值','助手观察（非人工金标）','人工复核','人工注释'],'rows':caserows,'widths':[8,32,35]+[65]*6+[16,18,65,20,44],'formats':{'J':'0.000000','K':'0.000000'},'manual_columns':['M','N']}
      ],'rounds':[[k]+[s['metrics'][m][k] for m in metrics] for k in ds],
      'contrasts':[[m,s['seed44_minus_comparators'][m]['DeepSeek_mean']['delta'],*s['seed44_minus_comparators'][m]['DeepSeek_mean']['ci95']] for m in metrics],
      'notes':[
       '结论：固定Seed44在这100条有意偏难的挑战文本上三项均领先DS10均值；三项按组/轮次重采样描述区间均高于零。不是全面胜出的证明。',
       '此前300条测试Seed44仍落后DeepSeek：COMET 0.83346 vs 0.84591，BLEU 47.02 vs 48.85，chrF 58.00 vs 59.27。',
       '隔离：被选模型实际SFT6928与GRPO1003血缘及开发200/测试300零交集；废弃草稿有3条交集，原失败及事前修订保留，未删换挑战条目。',
       '评分：全部1300全文可评，COMET实际容量510（含特殊token）；没有截断、删条、补罚分。所有输出自然结束，无空译或512上限停止。',
       '参考质量：原项目译文未改写、未经人工金标认证；只复核10个极端案例，全部100人工评价未运行。高自动分不等于没有漏译/角色错误。',
       f'费用：DeepSeek1000/1000调用成功，硬上限$5；保守预留${api["conservative_reserved_usd"]:.6f}，按实际token及峰时全miss价估算不超过${api["successful_usage_peak_estimate_usd"]:.6f}，账单未核实。',
       '边界：挑战集现已暴露，不据此重新选模型或调参；定时和训练保持停止；桌面Windows/Linux导出包未改，本表成绩属于原生MLX4bit推理。'
      ]}
    write(Q/'archive-data.json',data)
    out=['# 挑战集最终评测：Seed44在本组领先','', '100条、40分组；固定原生MLX4bit Seed44第500组，未更新参数。三组本地300译文和DeepSeek十轮1000译文均完整完成，独立全文/token/来源/评分核查通过。','', '| 系统 | COMET | BLEU | chrF |','|---|---:|---:|---:|']
    out += [f'| {r[0]} | {r[2]:.5f} | {r[3]:.2f} | {r[4]:.2f} |' for r in summaryrows]
    out += ['', '| Seed44−DS10 | 差值 | 95%描述区间 |','|---|---:|---|']+[f'| {a} | {b:+.5f} | [{c:.5f}, {d:.5f}] |' for a,b,c,d in data['contrasts']]
    out += ['', *[n+'\n' for n in data['notes']], '区间使用固定协议2000次按泄漏组及DeepSeek轮次重采样；仅描述这一固定候选与本组数据，不替代多训练种子或独立人工评价。','', '可填写评价：challenge100-review.csv；全部系统全文及逐条分数：comparison.local.json；十个极端样例：selected-case-review.json。主工作簿新增挑战集结果、挑战集100对照、挑战集案例。原始输出/停止/token/API回包及失败保存在 runs/2026-10-12_challenge100_01，协议见 configs/challenge100_20261012.json 和 isolation amendment。']
    (R/'README_ZH.md').write_text('\n'.join(out)+'\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
    fig,axes=plt.subplots(1,3,figsize=(13,4.2),layout='constrained')
    for ax,m in zip(axes,metrics):
      vals=[s['metrics'][m][k] for k in ['base','sft','seed44']]+[s['DeepSeek_ten_repeat_spread'][m]['mean']]
      ax.bar(['Base','SFT','Seed44','DS10 mean'],vals,color=['#9ba9bc','#5e89ba','#31826f','#b97a49'])
      ax.set_ylim(0,1 if m=='COMET' else 100);ax.set_title(m);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
      for i,v in enumerate(vals):ax.text(i,v+(0.015 if m=='COMET' else 1.5),f'{v:.5f}' if m=='COMET' else f'{v:.2f}',ha='center',fontsize=9)
    fig.suptitle('Frozen challenge100: all 1,300 full translations scored',fontsize=14)
    fig.savefig(R/'challenge-metrics.png',dpi=170);plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(12,3.5),layout='constrained')
    for ax,(m,d,lo,hi) in zip(axes,data['contrasts']):
      ax.axvline(0,color='#777',lw=1);ax.errorbar(d,0,xerr=[[d-lo],[hi-d]],fmt='o',color='#31826f',capsize=5)
      ax.set_yticks([]);ax.set_title(m);ax.set_xlabel('Seed44 minus DS10 mean');ax.grid(axis='x',alpha=.2)
    fig.suptitle('95% descriptive intervals: 40 groups and 10 API rounds',fontsize=13)
    fig.savefig(R/'challenge-differences.png',dpi=170);plt.close(fig)
    write(Q/'archive-preparation.json',{'status':'PREPARED_NOT_WORKBOOK_COMMITTED','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sources':data['sources'],'manual_cells':220,'all13_full_texts':1300,'reviewed_extreme_cases':10,'module_counts':dict(Counter(x['module'] for x in rows))})
    print('Archive data, README and two figures created; workbook still pending.')
if __name__=='__main__':main()
