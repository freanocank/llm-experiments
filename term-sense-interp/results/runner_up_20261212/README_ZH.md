# 四次都译成同一个词，换一批示例后还会变吗？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

[研究摘要](研究摘要.md) · [逐句复核](逐句复核.html) · [逐句结果](outcomes.csv) · [复算说明](REPLICATION.md)

*Sandals violate the restaurant’s dress code.* 让 Qwen2.5-7B 翻译这句话里的 *code*，前四次都是“规定”，排第二的也总是“代码”。换一批示例后，“代码”反超了两次。一次用的是游戏示例，另一次用的是日常示例。

前两名的分差能帮我们提前找出这些句子吗？我们选了 96 个英语名词，每词配四个句子。每句换十套示例，两款基础模型一共生成 7,680 条译文。先按模型分别筛出前四次译文完全相同、首词元也相同且独占第一的句子。再看模型生成第一个译文词元时，第一名比第二名高出多少分。把四次分差取平均，从小到大排列。

| 模型 | 入选句数 | 优先复查的四分之一 | 换用三套新游戏示例后首词元至少变过一次 | 优先复查能找到多少 |
|---|---:|---:|---:|---:|
| Qwen2.5-7B | 339 | 85 | 14 | 13 |
| Yi-1.5-9B | 315 | 79 | 39 | 28 |

在同一批入选句子里，只按第四次分差排序，也能分别找到 13 句和 26 句。这次检验关注模型的输出是否稳定，译文质量没有打分。

## 用保存的输出复算

安装 NumPy 后，在本目录运行 `python3 -B reproduce.py`。脚本先核对 [70 个文件的 SHA-256](SHA256SUMS)，再离线复算各项结果，无需模型权重。环境版本和可选的分词器核验步骤见[复算说明](REPLICATION.md)。下载[逐句复核页](逐句复核.html)后可直接在浏览器里打开。

## 运行记录

| 模型 | 前四组示例 | 留出的六组示例 |
|---|---|---|
| Qwen2.5-7B | [记录](qwen_early_run01/README_ZH.md) · [日志](qwen_early.log) | [记录](qwen_test_run01/README_ZH.md) · [日志](qwen_test.log) |
| Yi-1.5-9B | [记录](yi_early_run01/README_ZH.md) · [日志](yi_early.log) | [记录](yi_test_run01/README_ZH.md) · [日志](yi_test.log) |

[完整提示核验](full_forward/README_ZH.md)对全部 7,680 条提示另算了一遍首步分数。

## 设计与本地锁

[protocol.md](protocol.md) · [design_lock.json](design_lock.json) · [design.py](design.py) · [freeze.py](freeze.py) · [examples.txt](examples.txt) · [games.txt](games.txt) · [tech.txt](tech.txt) · [general.txt](general.txt) · [packs.json](packs.json) · [sources.jsonl](sources.jsonl) · [qwen_inputs.json](qwen_inputs.json) · [yi_inputs.json](yi_inputs.json) · [disjoint.json](disjoint.json) · [inventory.py](inventory.py) · [previous_targets.json](previous_targets.json)

## 生成和预测

[run.py](run.py) · [forecast.py](forecast.py) · [predictions.jsonl](predictions.jsonl) · [prediction_lock.json](prediction_lock.json)

## 主分析与复算

[estimates.json](estimates.json) · [outcomes.csv](outcomes.csv) · [analyze.py](analyze.py) · [test_analysis.py](test_analysis.py) · [independent.py](independent.py) · [audit.py](audit.py) · [structural_audit.json](structural_audit.json) · [tokenizer_audit.json](tokenizer_audit.json) · [reproduce.py](reproduce.py)

## 补充核对

[influence.py](influence.py) · [influence.json](influence.json) · [exact_destination.py](exact_destination.py) · [exact.json](exact.json) · [exact_sensitivity.py](exact_sensitivity.py) · [exact_sensitivity.json](exact_sensitivity.json) · [fullcheck.py](fullcheck.py) · [portable_check.py](portable_check.py) · [token_cases.py](token_cases.py) · [token_cases.json](token_cases.json) · [examples_audit.py](examples_audit.py)

[表格数据与核验](paper/README_ZH.md) · [查看器生成脚本](viewer.py) · [页面模板](viewer.html.in)

[返回实验结果](../README_ZH.md)
