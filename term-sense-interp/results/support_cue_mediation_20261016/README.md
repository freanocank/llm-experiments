# 四个语境词里，哪些词要一起恢复？

[七轮实验](../README_ZH.md) · [English overview](../README.md) · [上一轮](../support_sentence_mediation_20261016/README.md) · [下一轮](../support_natural_cue_20261016/README.md)

2026 年 10 月 16 日 · Qwen2.5-7B Base · *support* 第 6 轮，共 7 轮

让 Qwen2.5-7B Base 读原句时看不到前面的游戏示例，它把 *support* 译成「支持」。现在把 *roamed*、*mid*、*two*、*kills* 四个词分组，恢复它正常看过游戏示例时在这些位置算出的数值。

**15 种非空组合里，只有两种能让模型改答「辅助」。** 一种是 *roamed*、*mid*、*kills* 三个词，另一种是加上 *two*。两种都在每一层恢复对应位置。[完整组合表](analysis/natural_word_replays.csv)还列出了日常示例、等幅变化和随机方向的对照，这些对照都答「支持」。

[每次只恢复一层](analysis/one_shot.csv)，28 次都没有得到「辅助」。第 11 至 14 层得到「支援」，其他层得到「支持」。这里没测只恢复连续几层会怎样。[下一轮](../support_natural_cue_20261016/README.md)允许模型正常读完示例和原句，再试这三个词。[四轮报告](../support_natural_cue_20261016/REPORT.md)汇总了两种条件。

**In English**  Two of 15 groups restored 辅助 when copied across layers. Both contained *roamed*, *mid* and *kills*. Adding *two* made no difference to the word chosen.

## 核对这 219 条记录

[实验方案](frozen/design.json) · [实验输入](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/term-sense-interp/results/support_cue_mediation_20261016/frozen/records.jsonl)（[文件页](frozen/records.jsonl)） · [运行代码](code/) · [原始回答](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/term-sense-interp/results/support_cue_mediation_20261016/runs/qwen7b_base_plain/records.jsonl)（[文件页](runs/qwen7b_base_plain/records.jsonl)） · [结果汇总](analysis/summary.json)

[运行配置](runs/qwen7b_base_plain/records.run.json)和[运行状态](status.json)记录了这次生成的条件。[程序复核记录](evidence/independent_verification.json)显示，7,115 项检查全部通过。
