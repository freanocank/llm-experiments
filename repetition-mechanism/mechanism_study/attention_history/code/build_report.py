"""Create source-linked figures and the second-round methods/results/conclusions."""
import json
import os
from pathlib import Path
import statistics
import sys

STUDY=Path(__file__).resolve().parents[1];ROOT=STUDY.parent;HEAD=STUDY/'head_followup'
sys.path.insert(0,str(ROOT/'code'))
from common import load_jsonl,now,save_json


def label(rid):
    return rid.split('__')[1]+' / '+rid.rsplit('shots',1)[1]+' 组示例'


def main():
    a=json.loads((STUDY/'derived_results.json').read_text())
    h=json.loads((HEAD/'derived_results.json').read_text())
    assert a['validation']['status']==h['validation']['status']=='PASS'
    cases=load_jsonl(STUDY/'frozen/inputs.jsonl');ids=[r['record']['record_id'] for r in cases]
    native=[r for r in load_jsonl(STUDY/'runs/calibrations.jsonl') if r['mode']=='native']
    baselines=[]
    for r in native:
        ps=[x['original_cycle_expected_probability'] for x in r['trace']]
        es=[x['eos_probability'] for x in r['trace']]
        baselines.append({'record_id':r['record_id'],'repeat_min':min(ps),'repeat_mean':statistics.mean(ps),
            'repeat_max':max(ps),'eos_max':max(es),'eos_mean':statistics.mean(es)})
    save_json(STUDY/'baseline_probabilities.json',baselines)
    figs=STUDY/'figures';figs.mkdir(exist_ok=True)
    os.environ['MPLCONFIGDIR']=str(STUDY/'support/matplotlib')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties
    font=Path('/Library/Fonts/Arial Unicode.ttf')
    if font.exists():plt.rcParams['font.family']=FontProperties(fname=font).get_name()
    plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False,
        'font.size':10,'figure.facecolor':'white','axes.titlepad':12,'savefig.facecolor':'white'})
    groups=['early','mid1','mid2','late','all'];gl=['1–7 层','8–14 层','15–21 层','22–28 层','全部层']
    fig,axes=plt.subplots(2,2,figsize=(12,8),sharey=True,layout='constrained')
    for ax,rid in zip(axes.flat,ids):
        rr=[next(r for r in a['comparisons'] if r['record_id']==rid and r['group']==g) for g in groups]
        ax.bar(range(5),[r['loop_mask_prefix'] for r in rr],color='#b94c37',width=.42,label='屏蔽循环历史')
        for i,r in enumerate(rr):
            controls=[r['preloop_recent_prefix']]+r['preloop_random_prefixes']
            ax.scatter([i-.18+j*.12 for j in range(4)],controls,color='#286d81',s=28,zorder=3,
                label='等数量较早位置对照' if i==0 else None)
            ax.text(i,r['loop_mask_prefix']+1.2,str(r['loop_mask_prefix']),ha='center',color='#7c3224')
        ax.set_xticks(range(5),gl);ax.set_ylim(-1,63);ax.set_yticks([0,12,24,36,48]);ax.set_title(label(rid))
        ax.grid(axis='y',alpha=.16);ax.set_axisbelow(True)
    axes[0,0].legend(loc='upper right',fontsize=9)
    for ax in axes[:,0]:ax.set_ylabel('首次偏离前，与原循环一致的 token 数')
    fig.suptitle('读取循环历史会影响原句；改变原句不等于停止重复',fontsize=17)
    fig.savefig(figs/'history_mask.png',dpi=180);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(12,4.8),sharey=True,layout='constrained')
    for ax,k in zip(axes,[8,24]):
        rr=[next(r for r in h['comparisons'] if r['record_id']==rid and r['k']==k) for rid in ids]
        ax.bar(range(4),[r['target_prefix'] for r in rr],color='#b94c37',width=.45,label='候选头屏蔽循环历史')
        for i,r in enumerate(rr):
            ax.scatter([i-.12,i,i+.12],r['random_prefixes'],color='#286d81',s=28,zorder=3,
                label='同层等数量随机头' if i==0 else None)
            ax.text(i,r['target_prefix']+1,str(r['target_prefix']),ha='center',color='#7c3224')
        ax.set_xticks(range(4),[label(r).replace(' / ','\n') for r in ids]);ax.set_ylim(-1,60)
        ax.set_yticks([0,12,24,36,48]);ax.grid(axis='y',alpha=.16);ax.set_axisbelow(True)
        ax.set_title(f'合成序列得分最高的 {k} 个查询头')
    axes[0].set_ylabel('首次偏离前，与原循环一致的 token 数');axes[1].legend(loc='upper right',fontsize=9)
    fig.suptitle('擅长按前文复制的头，是否也维持这些自然循环？',fontsize=17)
    fig.savefig(figs/'candidate_heads.png',dpi=180);plt.close(fig)
    controls=[r for r in a['trials'] if r['mode'].startswith('prefix')]
    departures=sum(r['loop_mask_prefix']<48 for r in a['comparisons'])
    selective=sum(r['selective_vs_all_four_controls'] for r in a['comparisons'])
    control_departures=sum(r['original_cycle_prefix_tokens']<48 for r in controls)
    target_departures=sum(r['target_prefix']<48 for r in h['comparisons'])
    random_departures=sum(v<48 for r in h['comparisons'] for v in r['random_prefixes'])
    phase_departures=sum(r['target_prefix']<48 for r in h['phase_comparisons'])
    phase_control_departures=sum(v<48 for r in h['phase_comparisons'] for v in r['other_phase_prefixes'])
    eos_a=sum(r['eos'] for r in a['trials']);eos_h=sum(r['eos'] for r in h['trials'])
    baseline_table='\n'.join(f"| {label(r['record_id'])} | {100*r['repeat_mean']:.2f}% | {100*r['repeat_min']:.2f}% | {100*r['eos_max']:.5f}% |" for r in baselines)
    layer_table='\n'.join('| '+label(rid)+' | '+' | '.join(str(next(r['loop_mask_prefix'] for r in a['comparisons'] if r['record_id']==rid and r['group']==g)) for g in groups)+' |' for rid in ids)
    head_table='\n'.join(f"| {label(r['record_id'])} | {r['k']} | {r['target_prefix']} | {' / '.join(map(str,r['random_prefixes']))} |" for r in h['comparisons'])
    restore_table='\n'.join(f"| {label(r['record_id'])} | {r['blocked_prefix']} | {r['restored_phase_prefix']} | {' / '.join(map(str,r['restored_random_prefixes']))} |" for r in a['restoration'])
    phase_table='\n'.join(f"| {label(r['record_id'])} | {r['target_prefix']} | {' / '.join(map(str,r['other_phase_prefixes']))} |" for r in h['phase_comparisons'])
    examples=[]
    for case in cases:
        rid=case['record']['record_id'];r=next(r for r in a['trials'] if r['record_id']==rid and r['mode']=='loop' and r['group']=='all')
        examples.append(f"**{label(rid)}**，原周期 {case['cycle']['period']} token；全部层屏蔽后的完整 48-token 输出：\n\n```text\n{r['output']}\n```\n")
    text=f'''# 循环为什么维持：重复历史与注意力头的第二轮实验

完成日期：2026-09-19。模型：本地 Qwen2.5-7B-Instruct，BF16 / MPS，原始贪心解码。代码、输入快照、逐步掩码、完整输出与本报告都在本目录。前一轮入口：[原报告](../REPORT.md)。

**本轮结论：这四个案例的“原句循环”依赖对循环历史的读取，但切断这种读取后，模型仍会产生别的重复。我们缩小了维持原句的因果路径，还没有完整解释持续复读和不结束的内部机制。**

实验含 116 条历史/位置干预、12 条计算路径校准，以及 56 条头级追查（其中 8 条零掩码校准），均已完成和校验。这些是四个既有案例上的条件数，不是新增的 184 个独立样本。

## 1. 实验方法

### 把“为什么一直维持”分成三个可检验的问题

1. 下一步为什么还接原来的词，而不是结束？记录循环续接 token 与 EOS（结束标记）的概率。
2. 它是否需要读取自己刚才生成的循环？在注意力计算时屏蔽这些历史位置，并与相同数量的较早位置比较。
3. 如果确实依赖历史，是否靠“前面 A 后面是 B，现在遇到 A 就续写 B”的特定头/位置？先独立筛选候选头，再做位置与头级干预。

token 是模型处理的文字单位，不总等于一个汉字。主要指标为“首次偏离前，与原周期完全一致的 token 数”：48 表示整个观测窗口都未偏离；0 表示第一个 token 就不同。另记 EOS 和新出现的周期。**偏离旧循环不等于恢复正常，也不等于不存在其他重复。**

### 材料与共同起点

纳入冻结数据中全部四条符合本次短周期条件的 Instruct 普通文本循环：craft 的 0/1/8 组示例，support 的 0 组示例。每条都从自然生成已经完成四份循环的位置开始，复制同一缓存继续生成，最长 48 token。输入文字、位置编号和模型权重不变；本轮没有重新比较 Base，也没有扩展术语样本。

实际选择与 token 原文见 [冻结输入](frozen/inputs.jsonl)。主方案在运行前登记：[PLAN.md](PLAN.md)；头级追查是在首条主实验结果出现后追加的适应性实验，开始前另行登记：[头级方案](head_followup/PLAN.md)。

### 历史屏蔽与位置恢复

分别在 1–7、8–14、15–21、22–28 层，以及全部 28 层，持续屏蔽循环起点至当前 token 之前的历史。每组配四个数量匹配对照：紧邻循环之前的位置，以及三个固定种子的随机较早位置。始终保留当前 token 和位置 0。屏蔽是精确的负无穷注意力掩码，避免上一轮微小 BF16 向量扰动被舍入为零的问题。

在全部层屏蔽的基础上，再只恢复每轮“下一 token”所处的位置，并与恢复每轮一个其他位置的三个对照比较。若当前输入位置为 q、原周期为 p，目标位置为 q+1−p、q+1−2p……。一旦生成偏离，这只是原周期的固定位置诊断，不再声称对应当前内容。

### 独立筛选候选头，再检查自然循环

从冻结提示词的普通 token 池中，每次无放回抽 50 个不同 token，重复四遍；共五个固定种子。对全部 784 个查询头，统计它们在第 2–4 遍中指向前一遍“下一 token 位置”的注意力均值。取最高的 8 个和 24 个头，同一组候选用于四个自然循环。它们的筛选不使用自然循环干预结果。

只在这些头屏蔽循环历史；与同层、同数量、排除候选头的三个随机头集比较。24 个候选头另做更窄的测试：只屏蔽周期下一词位置，对照每轮屏蔽一个其他位置。原始排名与所有随机集合见 [8 头选择](head_followup/runs/selection_k8.json)、[24 头选择](head_followup/runs/selection_k24.json)。这里的“头”是查询头，不是共享的 KV 头。

### 论文实际改变了什么

- [Mahaut 与 Franzon，2025](https://arxiv.org/html/2504.01100v2) 把自然循环与人为诱发的复制分开，并报告了高换行注意力与换行干预无效果之间的区别。因此本轮分别做观测、位置干预、恢复和合成复制探针，不把注意力高当作因果机制。
- [Doan、Hiraoka 与 Inui，2025，§3.4](https://aclanthology.org/2025.ijcnlp-long.153.pdf) 提供具体的“50-token 随机序列 × 4 次重复 × 5 次抽样”头筛选设计；本轮实际采用它，再检验其候选头能否解释本地自然循环。

这属于方法改编，不是整篇复现。我们的池来自 {h['validation']['probe_pool_size']} 个本地提示 token，未采用原论文按参考语料排除最常见/最罕见各 4% token 的方案；模型是 Instruct，自然循环样本也不同。没有复现两篇论文的训练检查点、全部任务或所有消融。

## 2. 实验结果

### 原循环中的下一词优势很强

四条无干预轨迹都继续了原周期 48 token。下表是这 48 个实际位置上的概率，不是长句联合概率，也不能证明无限持续。

| 案例 | 原周期下一 token 的平均概率 | 最低概率 | EOS 的最高概率 |
|---|---:|---:|---:|
{baseline_table}

在贪心解码中，每步都选当时得分最高的 token。这里原周期 token 在全部观测步获选，结束标记始终没有胜出。这直接说明了“这 48 步怎么继续的”，还没有解释分数为何形成。

### 屏蔽循环历史会破坏原句，但没有让模型结束

表中数字是原周期保持的前缀长度；无干预均为 48。

| 案例 | 1–7 层 | 8–14 层 | 15–21 层 | 22–28 层 | 全部层 |
|---|---:|---:|---:|---:|---:|
{layer_table}

20 个“案例 × 层组”中，{departures} 个偏离旧周期；{selective} 个在目标偏离的同时，四个较早位置对照均保持 48 token。80 条较早位置对照中有 {control_departures} 条也偏离，全部发生在 craft/1 的后层或全部层条件，因此不能把它们略去后声称所有对照都无影响。

尤其是全部层屏蔽：四个案例分别只保持 1、1、0、0 token，之后全部出现了新的短周期片段；{eos_a}/116 条历史/恢复实验输出 EOS。下面图里的柱子降低只代表旧周期变化。

![历史屏蔽与四个较早位置对照](figures/history_mask.png)

### 只恢复“上一轮下一词位置”没有恢复原循环

| 案例 | 全部历史被屏蔽 | 恢复目标位置 | 三个其他位置恢复对照 |
|---|---:|---:|---|
{restore_table}

四例都没有恢复到 48 token。这个结果不支持“只要开放那些位置就足够维持原句”的强解释。由于其余循环信息仍被大范围屏蔽，也不能反过来证明这些位置或复制机制完全无用。

### 合成复制表现好的头，没有给出统一的自然循环开关

| 案例 | 候选头数 | 候选头干预后原周期前缀 | 三个同层随机头对照 |
|---|---:|---:|---|
{head_table}

候选头历史屏蔽在 {target_departures}/8 个条件偏离；随机头对照在 {random_departures}/24 个条件偏离。两条偏离输出仍反复讲同样的内容。craft/0 屏蔽前 8 个头会偏离，扩大到包含这 8 个头的前 24 个反而保持原周期，说明效果并不随候选数量单调增加。不能仅凭合成探针得分，认定这些头就是四条自然循环的共同必要机制。

![候选头与按层匹配随机头](figures/candidate_heads.png)

在 24 个候选头上进一步只屏蔽周期下一词位置：

| 案例 | 屏蔽下一词位置 | 三个同数量其他位置对照 |
|---|---:|---|
{phase_table}

目标位置干预 {phase_departures}/4 偏离，其他位置对照 {phase_control_departures}/12 偏离。头级实验共有 {eos_h}/56 条输出 EOS。各条件完整输出均在 [头级结果表](head_followup/trial_results.csv)，不只报告有效案例。

## 3. 从结果得到的结论

**得到因果支持的是“历史读取参与维持具体原句”。** 在早层屏蔽循环历史，四例全部偏离，而同数量较早历史对照均未偏离；全部层屏蔽也让四例立即或一个 token 后偏离。这比只看到内部激活相关性更进一步。

**尚未解释清楚的是“为什么仍停不下来”。** 全部层历史屏蔽后，原句被打乱却又形成其他重复。本实验无法把低 EOS、剩余状态、当前 token 的自注意力、FFN 与其他历史的作用分解完，也没有发现一个干预后稳定正常结束的共同开关。

**可以提出的工作假设：** 模型不断把刚生成的内容接回输入，循环中的上下文使相同续接持续占优；历史读取帮助维持具体文字，但“继续生成且不结束”还受其他内部信息与路径支持。前半部分有本轮局部证据，后半部分的具体电路仍待验证。不能由本轮结果进一步宣称“每多重复一遍概率一定上升”——本轮没有做这个剂量关系实验。

论文的价值在于提供能推翻简单解释的检验：**擅长复制的头是否也维持自然循环、特定历史位置是否必要或足够、打破原句是否真的恢复任务。** 这几项不能由“会做激活替换”自动回答。本轮并未证明一个完整的“循环吸引子”或统一复读电路。

## 4. 解释边界与验证

- 只有四个冻结案例、两个术语、一种模型及一种解码设置；层组和种子不算独立样本，不作总体发生率或显著性推断。
- 循环历史比对照历史更近。因此区域屏蔽差异仍可能部分反映一般的近期上下文依赖，不能单独证明“专门识别重复”的功能。
- 掩码改变注意力归一化；当前 token 始终保留，在部分层/头干预时其他路径仍可携带循环信息。这不是从模型中彻底删除全部循环记忆。全部层强屏蔽后的新短周期也可能是干预造成的新退化，不能作为“原循环背后存在第二个独立复读模块”的证据。
- 48 token 对较长周期不足三轮。新周期检测为“至少三份完全相同的片段”，未检出不能解释为不重复。主要指标依赖已知原周期，不受这一检测门槛影响。
- 未在正常翻译集合上验证能力保留，输出变化、乱码和其他循环都不算修复；本轮没有训练模型或作可部署修改。
- 12 条主校准全部复现自然序列；透明包装与零掩码的起点全词表最大分数差均为 0。8 条头维零掩码校准也完全复现原序列。主实验与头级实验的逐步位置/头集合、计数、源文件和输出散列均验证通过。
- 记录注意力时使用实际 Q/K 的 FP32 诊断重算；真实输出仍由原 SDPA 产生。观察用注意力值不直接当作低精度内核输出或因果贡献。
- 两次启动前的路径校验错误均保留：主实验发现旧报告已重排目录；头级第一次把符号链接解析路径与旧配置路径比较。两次均在模型加载前退出，无推理数据被挑选或丢弃。修正后的实验继续验证原始数据、配置/分词器散列、权重大小和修改时间；没有计算完整权重 SHA。

验证文件：[主验证](validation.json)、[头级验证](head_followup/validation.json)。模型加载/运行清单：[主清单](runs/run_manifest.json)、[头级清单](head_followup/runs/run_manifest.json)。

## 5. 可复查的输出例子

以下为全部层屏蔽的四条完整输出。它们直观说明“旧句消失”为什么不等于“复读问题解决”。

{chr(10).join(examples)}

## 6. 文件与复算

- [主结果 CSV](trial_results.csv)：116 条条件、完整文本与概率；[历史对照汇总](history_comparisons.csv)、[恢复汇总](position_restoration.csv)。
- [头级结果 CSV](head_followup/trial_results.csv)：56 条条件；[候选头](head_followup/selected_heads.csv)、[头级对照](head_followup/head_comparisons.csv)、[位置对照](head_followup/phase_comparisons.csv)。
- [所有头的自然注意力观测](attention_by_head.csv)：包含按位置数量归一化的下一词/换行注意力；只作观察，不用其挑选自然循环干预的候选头。
- [主原始逐步记录](runs/trials.jsonl)、[头级原始逐步记录](head_followup/runs/trials.jsonl)、各自 `frozen/` 中的运行前代码和方案快照。

只复算校验与报告，无需加载模型：

```sh
cd /workspace/llm-translation-lab/repetition-mechanism
PYTHONDONTWRITEBYTECODE=1 /workspace/llm-translation-lab/term-sense-interp/.venv/bin/python attention_history/code/analyze.py
PYTHONDONTWRITEBYTECODE=1 /workspace/llm-translation-lab/term-sense-interp/.venv/bin/python attention_history/head_followup/code/analyze_heads.py
PYTHONDONTWRITEBYTECODE=1 /workspace/llm-translation-lab/term-sense-interp/.venv/bin/python attention_history/code/build_report.py
```

推理脚本为 `code/run.py` 与 `head_followup/code/run_heads.py`。它们拒绝覆盖已有运行清单；本次推理已完成，不应为查看结果再次加载模型。文件整体封存后，重生成报告会改变生成时间或派生文件散列，应重新封存。
'''
    (STUDY/'REPORT.md').write_text(text)
    save_json(STUDY/'report_metrics.json',{'created_utc':now(),'history_conditions':116,'main_calibrations':12,
        'head_conditions_including_shams':56,'head_shams':8,'independent_cases':4,
        'history_departures':departures,'history_selective':selective,'earlier_controls_departures':control_departures,
        'head_target_departures':target_departures,'head_random_departures':random_departures,
        'phase_target_departures':phase_departures,'phase_control_departures':phase_control_departures,
        'history_eos':eos_a,'head_eos':eos_h})
    print(STUDY/'REPORT.md')


if __name__=='__main__':main()
