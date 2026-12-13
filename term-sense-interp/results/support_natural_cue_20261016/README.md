# 还是这三个词，反过来替换也有效吗？

[七轮实验](../README_ZH.md) · [English overview](../README.md) · [上一轮](../support_cue_mediation_20261016/README.md)

2026 年 10 月 16 日 · Qwen2.5-7B Base · *support* 第 7 轮，共 7 轮

这次 Qwen2.5-7B Base 可以正常读完整个提示。只给日常示例时，它把 *support* 译成「支持」。换入两组游戏示例后，它答「辅助」。我们只交换 *roamed*、*mid*、*kills* 对应的数值。*roamed* 占两个词元，所以每次换四个位置，只动一层。

**把日常示例下的数值放到游戏示例里，28 层中有 13 层让「辅助」变回「支持」。反过来，28 层中没有一层能把「支持」改成「辅助」。** 前一种变化出现在第 6 到 17 层以及第 19 层。

[逐层结果](analysis/natural_cue_layers.csv)还列出自身替换和同等幅度的随机对照。每层试四个随机方向，112 次中有 111 次答「辅助」，1 次答「支持」。第 6 层的反向替换和那一次随机改词时，两个候选的分数恰好相同。这里统计的是同一句话在不同操作下的回答。

[四轮报告](REPORT.md)从[示例与原句](../support_input_paths_20261016/README.md)、[句子中的位置](../support_sentence_mediation_20261016/README.md)和[语境词组合](../support_cue_mediation_20261016/README.md)讲到这次对照。

**In English**  With the full prompt visible, copying states from everyday examples into the game context changed 辅助 to 支持 at 13 of 28 layers. The reverse swap produced 辅助 at none of the 28.

## 核对这 200 条记录

[实验方案](frozen/design.json) · [实验输入](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/term-sense-interp/results/support_natural_cue_20261016/frozen/records.jsonl)（[文件页](frozen/records.jsonl)） · [运行代码](code/) · [原始回答](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/term-sense-interp/results/support_natural_cue_20261016/runs/qwen7b_base_plain/records.jsonl)（[文件页](runs/qwen7b_base_plain/records.jsonl)） · [结果汇总](analysis/summary.json) · [复查记录](audit/)

[运行配置](runs/qwen7b_base_plain/records.run.json)和[运行状态](status.json)记录了这次生成的条件。[程序复核记录](evidence/independent_verification.json)显示，2,857 项检查全部通过。
