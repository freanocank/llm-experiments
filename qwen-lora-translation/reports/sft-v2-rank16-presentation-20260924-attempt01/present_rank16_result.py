"""Archive descriptive contrasts, adverse examples and final curve provenance."""
from pathlib import Path
import datetime
import hashlib
import json
import shutil
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

QUEUE = Path(__file__).resolve().parent
ROOT = QUEUE.parents[1]
REPORT = ROOT / 'reports/sft-v2-rank16-vs-rank8-20260924'
PROGRESS = ROOT / 'reports/sft-v2-rank16-resume-progress-20260924-final'
OUTPUT = ROOT / 'reports/sft-v2-rank16-presentation-20260924'

def read(p):
    return json.loads(p.read_text())

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

summary = read(REPORT / 'summary.json')
rows = read(REPORT / 'comparison.local.json')
full = read(ROOT / 'reports/sft-v2-rank16-resumed-20260924/comparison.local.json')
audit = read(QUEUE / 'rank16-independent-audit.json')
assert audit['status'] == 'PASS'
assert audit['paired_manifest_sha256'] == sha(REPORT / 'manifest.json')
progress = read(PROGRESS / 'manifest.json')
assert progress['steps'] == 6928 and progress['supervised_tokens'] == 193092
for item in progress['files']:
    assert sha(PROGRESS / item['path']) == item['sha256']
run = ROOT / 'runs/2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01'
assert sha(PROGRESS/'train_steps_snapshot.jsonl') == sha(run/'logs/train_steps.jsonl')
assert sha(PROGRESS/'events_snapshot.jsonl') == sha(run/'logs/events.jsonl')
plot = read(PROGRESS / 'plot_data.json')
assert [x['step'] for x in plot['validation']] == [0,1000,2000,3000,4000,5000,6000,6928]
train = [json.loads(x) for x in (run/'logs/train_steps.jsonl').read_text().splitlines()]
for window in plot['windows']:
    part = train[window['first_step']-1:window['last_step']]
    tokens = sum(x['supervised_tokens'] for x in part)
    assert tokens == window['supervised_tokens']
    assert abs(sum(x['loss']*x['supervised_tokens'] for x in part)/tokens-window['loss']) < 1e-12
OUTPUT.mkdir(exist_ok=False)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig, axes = plt.subplots(1,3,figsize=(13,4.5))
records = []
for ax, metric in zip(axes,('COMET','BLEU','chrF')):
    for y, (name,label,color) in enumerate((('candidate_minus_control','Rank16 - rank8','#2D5278'),
                                          ('candidate_minus_deepseek','Rank16 - DeepSeek','#CA8A2D'))):
        d = summary['contrasts'][name][metric]
        low, high = d['paired_group_bootstrap_95_percent']
        ax.errorbar(d['delta'], y, xerr=[[d['delta']-low],[high-d['delta']]],fmt='o',capsize=4,color=color)
        ax.annotate(f"{d['delta']:+.5f}" if metric=='COMET' else f"{d['delta']:+.3f}",
                    (d['delta'],y),xytext=(0,12),textcoords='offset points',ha='center',fontsize=10)
        records.append({'metric':metric,'contrast':name,**d})
    ax.axvline(0,color='#666666',lw=.8,linestyle='--')
    ax.set_yticks([0,1],['Rank16 - rank8','Rank16 - DeepSeek'])
    ax.set_ylim(1.6,-.6);ax.set_title(metric);ax.set_xlabel('Score difference (95% descriptive interval)')
    ax.grid(axis='x',alpha=.15)
fig.suptitle('Rank16 on the fixed 200-item development set',fontsize=16)
fig.text(.035,.025,'21 leakage groups; 2,000 paired bootstrap samples. Repeated development exploration, no multiplicity adjustment.\nDeepSeek uses the original single-run cache. Final test/challenge unused. Overlapping intervals do not establish equivalence.',fontsize=9,color='#535D66')
fig.tight_layout(rect=(0,.13,1,.91),w_pad=2)
fig.savefig(OUTPUT/'paired-differences.png',dpi=170)
fig.savefig(OUTPUT/'paired-differences.svg')
plt.close(fig)
(OUTPUT/'plot-data.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
ordered = sorted(range(200),key=lambda i:(rows[i]['candidate_COMET']-rows[i]['control_COMET'],rows[i]['segment_id']))
case_ids = ordered[:3] + list(reversed(ordered[-3:]))
cases = [{**full[i],**rows[i],'COMET_delta_rank16_minus_rank8':rows[i]['candidate_COMET']-rows[i]['control_COMET']} for i in case_ids]
(OUTPUT/'metric-selected-cases.local.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2)+'\n')
counts = {'COMET_increase':sum(r['candidate_COMET']>r['control_COMET'] for r in rows),
          'COMET_decrease':sum(r['candidate_COMET']<r['control_COMET'] for r in rows),
          'COMET_equal':sum(r['candidate_COMET']==r['control_COMET'] for r in rows),
          'identical_translation':sum(r['candidate']==r['control'] for r in rows)}
text = '''# v2 真实语料：rank8 与 rank16

固定6928条、193092监督token、全32层、batch1、学习率5e-6，只提高LoRA rank。原第2000步adapter和Adam状态恢复后，321步重算的loss与梯度逐项差为0。6928有效更新完成，预定七节点中第6928步的参考token加权验证loss最低（1.21938568），据此选点。

| 系统 | COMET | BLEU | chrF |
|---|---:|---:|---:|
'''
for name,label in [('control','SFT rank8'),('candidate','SFT rank16'),('deepseek','DeepSeek 原单轮')]:
    text += '| '+label+' | '+' | '.join(f"{summary['aggregate_metrics'][m][name]:.5f}" for m in ('COMET','BLEU','chrF'))+' |\n'
text += '''
rank16相较rank8的COMET提高0.004345，95%配对分组描述区间[0.000081, 0.008858]。下界接近零，且未经多重校正。BLEU提高0.2656，区间[-0.5331, 1.1918]；chrF提高0.0827，区间[-0.4443, 0.7084]。不能把后两者断言为稳定提升。

相较DeepSeek原单轮，rank16的COMET仍低0.000882，BLEU低0.8187。差异区间跨零既不证明超过，也不证明等价。新的共享资料同期DeepSeek与额外十轮统计均保留在各自报告，不在此混合。最终test/challenge未使用，这不是最终泛化结论。

![配对差值与区间](paired-differences.png)

[完整训练曲线](../sft-v2-rank16-resume-progress-20260924-final/training-progress.png)保留全部6928步、继承的1000/2000验证点以及恢复边界。步耗时包含继承日志，不能作为本次运行的总墙钟时间或独立能耗。相比初轮1006条SFT，数据、步数、层数与学习率等均不同，只作整体方案描述；本页rank8/rank16控制对照仅改变rank。

逐项COMET方向计数（自动指标，不是人工正确率）：'''+str(counts)+'''。

以下六例按rank16减rank8的COMET差选取前三个下降与前三个上升，只用于定位现象，不能估计总体质量，也不把模型评分当人工真值。完整200条已在原始配对报告和Excel中保留。

'''
for c in cases:
    text += f"### {c['key']}\n\n"
    for label,key in [('原文','source'),('项目参考译文','reference'),('rank8','control'),('rank16','candidate'),('DeepSeek原单轮','deepseek')]:
        text += f"{label}：{c[key]}\n\n"
    text += f"COMET差（rank16−rank8）：{c['COMET_delta_rank16_minus_rank8']:+.5f}。人工判断待填写。\n\n"
text += '''来源：`../sft-v2-rank16-resumed-20260924/` 与 `../sft-v2-rank16-vs-rank8-20260924/` 的冻结报告。
独立核验：`../matrix-completion-queue-20260924/rank16-independent-audit.json`。核对全文与token容量，未重新运行神经评分、训练或API。
'''
(OUTPUT/'README_ZH.md').write_text(text)
shutil.copyfile(__file__,OUTPUT/Path(__file__).name)
stamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
(OUTPUT/'manifest.json').write_text(json.dumps({'utc':stamp,'sources':{str(REPORT.relative_to(ROOT)/'manifest.json'):sha(REPORT/'manifest.json'),str(PROGRESS.relative_to(ROOT)/'manifest.json'):sha(PROGRESS/'manifest.json')},'files':[{'path':f.name,'sha256':sha(f)} for f in sorted(OUTPUT.iterdir()) if f.is_file()]},ensure_ascii=False,indent=2)+'\n')
(QUEUE/'rank16-final-curve-source-check.json').write_text(json.dumps({'status':'PASS','utc':stamp,'progress_manifest_sha256':sha(PROGRESS/'manifest.json'),'steps':6928,'supervised_tokens':193092,'validation_nodes_including_initial':8,'windows':70,'visual_review':'COMPLETE_PNG_VIEWED_ALL_SIX_PANELS_AND_RESUME_BOUNDARY'},indent=2)+'\n')
print(json.dumps({'output':str(OUTPUT),'cases':6,**counts},ensure_ascii=False))
