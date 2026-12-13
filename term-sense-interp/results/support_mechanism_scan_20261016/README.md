# 换哪一层的计算结果，模型才会改口？

[七轮实验](../README_ZH.md) · [English overview](../README.md) · [上一轮](../support_mechanism_20261016/README.md) · [下一轮](../support_mechanism_joint_20261016/README.md)

2026 年 10 月 16 日 · Qwen2.5-7B Base · *support* 第 2 轮，共 7 轮

[首轮](../support_mechanism_20261016/REPORT.md)中，同一句 *support* 在日常示例下译成「支持」，换入四组游戏示例后译成「辅助」。现在保留日常示例，让 Qwen2.5-7B Base 读到提示末尾时，借用另一组输入在同一位置算出的数值。

**逐一换入 56 个模块的输出，没有一次改答「辅助」。换入第 22、23、24 或 25 层的整个状态，四次都改了。** 反过来换，第 20 至 25 层的整体状态都能把「辅助」换成「支持」。

[81 处替换结果](analysis/all_sites.csv)包括首轮的 7 处和本轮新增的 74 处。28 层各测一个注意力模块和一个前馈网络，前 25 层还测了整层状态。每处分别做正向、反向、自身替换和一次等距离随机替换。新增的 296 次替换加上两次原始回答复测，共 298 条。

两次复测先核对第一步的分数、8 个输出词元和 86 个向量。这次沿用原句，选择替换范围时已经看过首轮结果。[本轮报告](REPORT.md)说明怎样比较各层，[校验更正](evidence/validation_erratum.md)记录并列分数的排序处理。[三轮汇总](../support_mechanism_joint_20261016/REPORT.md)接着看同时替换多处的效果。

**In English**  None of the 56 individual module swaps changed 支持 to 辅助. Copying the full state after any one of blocks 22–25 did. All comparisons used one sentence.

## 核对这 298 条记录

[实验方案](frozen/design.json) · [运行代码](code/) · [原始回答](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/term-sense-interp/results/support_mechanism_scan_20261016/runs/qwen7b_base_plain/records.jsonl)（[文件页](runs/qwen7b_base_plain/records.jsonl)） · [结果汇总](analysis/summary.json) · [复查记录](audit/)

[运行配置](runs/qwen7b_base_plain/records.run.json)和[运行状态](status.json)记录了这次生成的条件。[程序复核记录](evidence/independent_verification.json)显示，3,449 项检查全部通过。
