"""Create the supplement from validated, condition-level results."""
import json
from pathlib import Path
import sys

PILOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PILOT.parent/'code'))
from common import load_jsonl


def main():
    data=json.loads((PILOT/'derived_results.json').read_text())
    validation=data['validation']
    assert validation['core_checks']=='PASS'
    groups=data['aggregates']
    trials=load_jsonl(PILOT/'results/loop_trials.jsonl')
    targets=data['target_trials']
    def group(shots,k,mode):
        return next(r for r in groups if (r['shots'],r['k'],r['mode'])==(shots,k,mode))
    def span(r):
        return str(r['prefix_min']) if r['prefix_min']==r['prefix_max'] else f"{r['prefix_min']}–{r['prefix_max']}"
    table='| 留出示例组数 | K | 候选置零：原循环持续 token | 随机置零：3 次范围 | 随机扰动：3 次范围（幅度匹配有失败） | 候选置零：聊天输出原样保留 |\n|---|---:|---:|---:|---:|---:|\n'
    for shots in [0,1,8]:
        for k in [128,1024]:
            target=group(shots,k,'target_zero')
            table+=f"| {shots} | {k} | {span(target)} | {span(group(shots,k,'random_zero'))} | {span(group(shots,k,'random_energy'))} | {target['chat_exact_preserved']}/6 |\n"
    totals={mode:{'trials':sum(r['trials'] for r in groups if r['mode']==mode),
                  'deviated':sum(r['deviated'] for r in groups if r['mode']==mode),
                  'eos':sum(r['eos'] for r in groups if r['mode']==mode),
                  'chat_trials':sum(r['chat_trials'] for r in groups if r['mode']==mode),
                  'chat_preserved':sum(r['chat_exact_preserved'] for r in groups if r['mode']==mode)}
            for mode in ['target_zero','random_zero','random_energy']}
    count_table='| 干预类型 | 偏离原循环 / 条件数 | 96 token 内 EOS | 原样保留聊天输出 / 检查次数 |\n|---|---:|---:|---:|\n'
    labels={'target_zero':'候选置零','random_zero':'同层同数量随机置零','random_energy':'随机扰动（幅度匹配未全部通过）'}
    for mode,t in totals.items():
        count_table+=f"| {labels[mode]} | {t['deviated']}/{t['trials']} | {t['eos']}/{t['trials']} | {t['chat_preserved']}/{t['chat_trials']} |\n"
    section='''### 2.6 补充：按论文筛选 FFN 候选，并持续抑制

参考 [Hiraoka 与 Inui 的 Repetition Neurons](https://aclanthology.org/2025.naacl-short.41/)，比较循环第二份开始前后各 30 token 的平均激活，按变化量筛选前馈网络候选坐标。用两个示例数量条件筛选，在第三个条件检验，轮换三次。K 预先固定为 128/1024，使用同层同数量随机置零和目标等范数的随机扰动对照。这里的坐标是 Qwen 门控后的乘积，属于明确的实现改编。

完成 48 次循环干预和 288 次聊天任务保留检查，均含对照。这三百余次仍来自三条循环与六条基础聊天任务的重复测量，不是几百条独立翻译样本。

96 表示观察窗口内从头到尾沿原循环；小于 96 表示首次偏离前仍相同的 token 数，不能直接读成“循环已修复”。聊天保留要求包括译词及 EOS 在内的完整 token 序列一致。

'''+table+'\n'+count_table+'''
“原样保留”是操作检查，不是翻译质量分；六个聊天任务也不能替代同格式、大语料的能力检查。幅度匹配的目标是门控坐标的变化幅度，未匹配经 down_proj 后的残差变化。

详细输出、逐条输出判读和方法限制见 [补充实验报告](neuron_pilot/REPORT.md)，所有条件见 [循环干预表](neuron_pilot/loop_results.csv) 与 [聊天输出保留表](neuron_pilot/chat_preservation.csv)。
'''
    warning=f"\n**补测数值限制：**随机扰动的逐层逐位置范数匹配有 {validation['energy_failed_loop_trials']}/18 个循环试验、{validation['energy_failed_chat_trials']}/108 个聊天试验超过 2% 相对误差。它们保留作探索记录，不用于宣称严格等幅度下的选择性效应。来源、候选排序、重放、置零与输出指标检查通过；补测整体标为 `VALIDATED_WITH_CONTROL_LIMITATION`，不标成全部 PASS。\n"
    section+=warning
    (PILOT/'report_section.md').write_text(section)
    body='''# FFN 候选筛查与持续抑制：补充实验

本轮是在首轮状态替换完成、收到用户补充论文之后登记并运行的探索。方案：[PLAN.md](PLAN.md)；与首轮的联系及完整解释：[主报告](../REPORT.md)。

## 1. 方法

以 Instruct 普通文本 craft 的 0/1/8 组自然循环为材料。第二份循环起点为精确循环起点加周期。发现时整段预填充并读取该点前后各 30 个输入 token 的平均激活；干预时按原自然轨迹逐 token 重放，保留已经形成的缓存。以门控后 FFN 坐标为单元，28 层各 18944 维。

每次留出一个条件，用另外两条的平均“后减前”排序，选 128 或 1024 个正变化最大的坐标。从预测第二份循环第一个 token 开始，持续置零；另设无变化 hook、三个同层同数量随机置零、三个同层同数量、目标等范数的随机扰动。每条最多续写 96 token，EOS 生效。设计上要求候选置零改变量与随机扰动在每个输入位置分别匹配，实际误差另行验收；随机扰动可能放大或反转坐标，不是单纯置零。

同一套候选从输入开始干预 craft/support × 0/1/8 组的六条聊天翻译，最多 16 token。记录原首行、完整输出、EOS，不将原词自动视为正确译法。共 48 次循环试验与 288 次聊天检查。

采用 [Hiraoka 与 Inui，NAACL 2025](https://aclanthology.org/2025.naacl-short.41/) 的窗口筛查与抑制思路，以及 [Doan 等，IJCNLP-AACL 2025](https://aclanthology.org/2025.ijcnlp-long.153/) 同时检查重复和任务表现的思路。本轮改变了单元实现、材料与样本量，不是完整复现。

## 2. 结果

'''+table+'\n'+count_table+'\n### 候选置零的全部六条实际续写\n\n'
    for r in targets:
        body+=f"**留出 {r['heldout_shots']} 组，K={r['k']}**：沿原循环 {r['original_cycle_prefix_tokens']} token；EOS={r['eos']}；精确循环检出={r['exact_cycle_detected']}。\n\n```text\n{r['text']}\n```\n\n"
    body+='### 候选置零后发生变化的聊天输出\n\n'
    body+='| 留出条件 | K | 聊天任务 | 原首行 | 干预后首行 | EOS |\n|---|---:|---|---|---|---|\n'
    for r in data['target_chat_changes']:
        body+=f"| {r['heldout_shots']} | {r['k']} | {r['chat_record'].replace('qwen7b_instruct_chat__','')} | {r['original']} | {r['first_line']} | {r['eos']} |\n"
    body+=f'''
### 验收

[validation.json](validation.json) 的来源、候选、重放和指标复算通过；整体状态为 `{validation['status']}`。9 条无干预基线复现自然输出，6 条循环无变化 hook 与 36 条聊天无变化 hook 完全一致；候选排序由保存的均值独立复算，并核对没有使用本轮留出条件。所有种子和随机坐标保留，随机集合与候选不重合、每层数量一致。随机扰动的幅度在实际 BF16 计算中的最大相对误差为 {validation['max_relative_energy_error']*100:.3f}%；随机缩放的最大值为 {validation['max_random_scale']:.2f}，大倍数可能来自随机坐标原值很小，不表示最终残差也扩大同样倍数；不能把扰动称为自然状态。

逐层逐位置匹配超过 2% 相对误差的试验为循环 {validation['energy_failed_loop_trials']}/18、聊天 {validation['energy_failed_chat_trials']}/108，详见 [energy_control_failures.json](energy_control_failures.json)。保留全部原始结果，不把这些试验用作严格等幅度的因果对照。初次验收确实因这一检查中止，错误日志保留为 `analysis_initial_failure.log`；候选置零与普通随机置零并不涉及这项缩放操作。

脚本、计划、来源与结果有哈希。运行日志在最终 COMPLETE 标记前做了初次哈希，验收同时检查该前缀与终止标记，并保存最终日志哈希。这不影响数值结果。

## 3. 解释与限制

'''
    review=PILOT/'interpretation.md'
    if review.exists(): body+=review.read_text()+'\n'
    else: body+='逐条输出判读尚待写入；此文件暂不作最终交付。\n'
    body+='''
激活筛查混合了位置、内容和重复变化；“前 30 token”也可能已经包含第一次重复片段，并不保证是完全正常的文本。只有同一个词、三个条件，不能外推到未见术语。候选数量只测试两个设定，负结果不否定论文在其模型和大语料上的发现。

精确循环定义要求至少三份相同 token 单元，96-token 窗口会漏掉更长周期及措辞变化的重复。没有检出精确循环不等于有意义地完成翻译。聊天保留检查与循环所在的普通文本格式不同，属于有限副作用检查。

本轮没有实施 Base 神经元对照、按层分别抑制、激活增强、注意力头定位、SAE 或模型训练。完整组件电路仍未确定。

## 文件

- [loop_results.csv](loop_results.csv)：48 条循环条件，含完整输出和精确循环诊断。
- [chat_preservation.csv](chat_preservation.csv)：288 条聊天检查。
- [aggregate_results.csv](aggregate_results.csv)：按留出条件、K、对照类型汇总。
- `results/*__selection.json`：候选排序、层分布、随机坐标。
- `vectors/`：三条发现材料的逐层前均值、后均值与差值。
- `frozen/`：实际运行的代码与计划。
'''
    (PILOT/'REPORT.md').write_text(body)
    print('Pilot report and main-report section written.')


if __name__=='__main__':main()
