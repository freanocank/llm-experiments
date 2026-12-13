# 只恢复 *support* 所在位置的状态，够吗？

[七轮实验](../README_ZH.md) · [English overview](../README.md) · [上一轮](../support_input_paths_20261016/README.md) · [下一轮](../support_cue_mediation_20261016/README.md)

2026 年 10 月 16 日 · Qwen2.5-7B Base · *support* 第 5 轮，共 7 轮

在前一轮里，Qwen2.5-7B Base 处理原句时看不到前面的游戏示例，译词从「辅助」变回「支持」。这一次仍然遮住示例，再把正常阅读时算出的数值逐层放回某些位置，看哪些位置能让「辅助」回来。

**只恢复 *support* 所在位置，没有用。恢复 *roamed mid* 和 *two kills* 这组语境词所在位置，模型又答了「辅助」。** 单独恢复其余正文或分隔符也没有这个效果。见[各组结果](analysis/trajectory_replays.csv)和[逐层替换](analysis/span_scan.csv)。

两份输入各有 177 个词元，按从 0 开始的编号，原句在 159 至 169，后面的术语行和作答提示在 170 至 176。每层都恢复整句时，答案、后缀状态和缓存全部复原。只在最后一层换整句，输出完全不变。这两项用来检查程序。[四轮报告](../support_natural_cue_20261016/REPORT.md)说明了对照条件。

[运行前的修正](evidence/preflight_notes.md)把位置检查限定到需要对齐的区域，改动发生在加载模型之前。[缓存复核](evidence/prefill_cache_audit.json)另做了五次提示读取，没有生成新词。

**In English**  Restoring the state at *support* alone did not recover 辅助. Restoring the group of context words across layers did. The five extra cache checks generated no answers.

## 核对这 191 条记录

[实验方案](frozen/design.json) · [实验输入](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/term-sense-interp/results/support_sentence_mediation_20261016/frozen/records.jsonl)（[文件页](frozen/records.jsonl)） · [运行代码](code/) · [原始回答](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/term-sense-interp/results/support_sentence_mediation_20261016/runs/qwen7b_base_plain/records.jsonl)（[文件页](runs/qwen7b_base_plain/records.jsonl)） · [结果汇总](analysis/summary.json) · [复查记录](audit/)

[运行配置](runs/qwen7b_base_plain/records.run.json)和[运行状态](status.json)记录了这次生成的条件。[程序复核记录](evidence/independent_verification.json)显示，6,716 项检查全部通过。
