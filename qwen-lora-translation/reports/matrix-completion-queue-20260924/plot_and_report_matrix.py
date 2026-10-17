#!/usr/bin/env python3
"""Make a separate immutable presentation from the verified full matrix."""
import json
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

QUEUE = Path(__file__).resolve().parent
ROOT = QUEUE.parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from sft_support import sha, utc, write_json

report = ROOT/'reports/shared-assets-valid-20260924'
out = ROOT/'reports/shared-assets-valid-20260924-presentation'
audit = json.loads((QUEUE/'matrix-independent-audit.json').read_text())
assert audit['status'] == 'PASS' and sha(report/'analysis-manifest.json') == audit['report_manifest_sha256']
summary = json.loads((report/'summary.json').read_text())
scored = summary['splits']['valid']
assert scored['records'] == scored['COMET_common_coverage'] == 200
out.mkdir(exist_ok=False)
labels = {'A':'A Base', 'B':'B Initial SFT', 'C':'C SFT + GRPO',
          'D':'D GRPO + diversity', 'E':'E DeepSeek Flash', 'F':'F Direct GRPO'}
arms = list(labels)
plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':10,
                     'axes.spines.top':False,'axes.spines.right':False})
fig, axes = plt.subplots(1,3,figsize=(14,5),sharey=True)
plot_data = {}
for ax,metric in zip(axes,('COMET','BLEU','chrF')):
    values = [scored['contrasts']['shared_assets_'+a]['metrics'][metric] for a in arms]
    point = [v['delta'] for v in values]
    lower = [v['paired_group_bootstrap_95_percent'][0] for v in values]
    upper = [v['paired_group_bootstrap_95_percent'][1] for v in values]
    y = np.arange(len(arms))
    ax.hlines(y, lower, upper, color='#426B90', linewidth=2)
    ax.scatter(point,y,color='#223C55',s=32,zorder=3)
    ax.axvline(0,color='#868E98',linestyle='--',linewidth=1)
    ax.set_title(metric+' change with shared assets')
    ax.set_xlabel('Condition 1 minus condition 0')
    ax.set_yticks(y,list(labels.values()))
    ax.grid(axis='x',alpha=.15)
    plot_data[metric] = dict(zip(arms,values))
axes[0].invert_yaxis()
fig.suptitle('Frozen glossary + style prompt: paired development comparison',fontsize=14)
fig.text(.03,.035,'200 records / 21 groups; 2,000 paired group bootstrap samples, 95% intervals, no multiplicity adjustment.\n'
         'Repeated development exploration; C/D/F use MetricX reward adaptation. Final test/challenge unused.',fontsize=9,color='#505A65')
fig.tight_layout(rect=(.015,.11,.99,.93),w_pad=2.5)
fig.savefig(out/'shared-assets-deltas.png',dpi=170)
fig.savefig(out/'shared-assets-deltas.svg')
plt.close(fig)
write_json(out/'plot-data.json',plot_data)
lines=['# 共享资料：完整开发集配对对照','',
       '每个系统均在同一200条、21个泄漏分组上生成并进行全文COMET、BLEU、chrF评分。条件0为基础提示；条件1仅在系统提示后加入原训练集归纳的17项术语和3条风格规则。没有新的训练，也没有使用最终test/challenge。','',
       '| 系统 | COMET 0 | COMET 1 | 差 | BLEU 0 | BLEU 1 | 差 | chrF 0 | chrF 1 |',
       '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
metrics=scored['aggregate_metrics']
for arm in arms:
    c0,c1=arm+'0',arm+'1'
    lines.append(f"| {labels[arm]} | {metrics['COMET'][c0]:.5f} | {metrics['COMET'][c1]:.5f} | {metrics['COMET'][c1]-metrics['COMET'][c0]:+.5f} | {metrics['BLEU'][c0]:.3f} | {metrics['BLEU'][c1]:.3f} | {metrics['BLEU'][c1]-metrics['BLEU'][c0]:+.3f} | {metrics['chrF'][c0]:.3f} | {metrics['chrF'][c1]:.3f} |")
lines += ['', '![共享资料分数变化](shared-assets-deltas.png)', '',
          'B仍是最初1006条SFT。C/D/F为冻结的MetricX奖励GRPO版本，不等于原论文COMET奖励复现。术语和风格同时加入，不能分别归因。本轮E0/E1为同期400次API请求；旧单轮及额外十轮均值保留，不进行最佳响应挑选。', '',
          '区间按21组配对重采样2000次计算，仅描述本开发语料的采样不确定性；未校正多次开发探索，不能据此宣称在最终测试超过大模型。完整逐条译文、正反案例与盲评样本见原评分报告；Excel人工评价留空待填写。', '',
          '原文、参考和完整候选逐条核对，所有12个单元均200条评分，无缩减分母。格式风险是脚本线索，并非人工确认的游戏运行错误。', '',
          '评分来源：../shared-assets-valid-20260924/summary.json；独立核验：../matrix-completion-queue-20260924/matrix-independent-audit.json。']
(out/'README_ZH.md').write_text('\n'.join(lines)+'\n')
write_json(out/'manifest.json',{'utc':utc(),'source_report_manifest_sha256':sha(report/'analysis-manifest.json'),
    'files':[{'path':p.name,'sha256':sha(p)} for p in sorted(out.iterdir()) if p.is_file()]})
print(json.dumps({'presentation':str(out),'status':'WRITTEN_VISUAL_QA_PENDING'}))
