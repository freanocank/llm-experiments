# 翻完一个词，模型会停下来吗？

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

同样的 20 个词，每词配三句游戏句，每句给两套示例。四种组合各看相同的 120 道题。分别让基础模型和指令模型读普通文本与聊天格式，只数前 32 个生成词元。

| 模型与输入 | 生成结束标记 | 多写了其他行 |
|---|---:|---:|
| 基础模型，普通文本 | 0/120 | 120/120 |
| 基础模型，聊天格式 | 0/120 | 120/120 |
| 指令模型，普通文本 | 3/120 | 118/120 |
| 指令模型，聊天格式 | 120/120 | 6/120 |

指令模型配聊天格式时，120 次都主动结束了回答，但其中 6 次仍多写了内容。「能停下来」和「只答一行」要分开看，译得对不对还需要看语境。

这批新增 120 条基础模型读聊天格式的回答，其他三组沿用已有记录。从长回答截出前 32 个词元，仍然只能算一次回答。[六个延长示例](../article_longgen_20260918/README_ZH.md)加上本批两条基础模型聊天示例，正好是报告第二张表的八行。

### 报告与计数

[REPORT.md](REPORT.md) · [summary.json](summary.json)

### 短回答比较与长回答示例

[long_examples.jsonl](long_examples.jsonl) · [short_comparison.jsonl](short_comparison.jsonl)

### 这批新增的回答

[base_chat_observations.jsonl](base_chat_observations.jsonl)

### 输入与设计

[frozen](frozen) · [plan.json](plan.json)

### 程序与执行记录

[analysis.log](analysis.log) · [code](code/README_ZH.md) · [run.log](run.log) · [status.json](status.json)
