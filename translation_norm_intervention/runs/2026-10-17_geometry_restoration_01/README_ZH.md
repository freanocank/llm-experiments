# 换回向量的哪一部分，原来的译词才会回来？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

先改变源词向量的长度，等这一层算完，再在同一个词的位置把原向量换回来。两种设置下，60 句都恢复了原答案。只换回长度或方向，结果就不同了。

| 换回什么 | 第 7 层乘 0.5 后，仍与原译不同 | 第 3 层乘 2 后，仍与原译不同 |
|---|---:|---:|
| 只换回长度 | 8/60 | 4/60 |
| 只换回方向 | 11/60 | 12/60 |
| 整个向量 | 0/60 | 0/60 |

在这两个位置，恢复长度找回的原答案更多。移到提示末尾再做同样的事，结果就变了。

## 记录和检查方法

60 条基线、960 条局部恢复和 48 条末层对照，共 1,068 条记录、24,020 项检查。[重新计算原向量](../../diagnostics/2026-10-17_restoration_donor_replay_01/README_ZH.md)的结果与实验使用的值一致。

[三项实验共用了哪些句子？](../../extension_reports/2026-10-17/README_ZH.md)

| 用途 | 文件 |
| --- | --- |
| 逐句输出与图表 | [analysis_v1](analysis_v1/README_ZH.md) |
| 原定方法和输入文件 | [frozen/protocol.json](frozen/protocol.json) |
| 逐条回答、分数及实际改动的位置 | [results.jsonl](results.jsonl) |
| 在 36 句上检查回答格式 | [taskability.json](taskability.json) |
| 实际执行次数和运行环境 | [status.json](status.json) · [runtime.json](runtime.json) |
| 数值和缓存检查的汇总与明细 | [technical-checks.json](technical-checks.json) · [technical-checks.jsonl](technical-checks.jsonl) |
| 另用程序核对设计和计算结果 | [independent-audit.json](independent-audit.json) |
| 仅保存在本地的两类数组 | [arrays](arrays/README_ZH.md) · [technical-arrays](technical-arrays/README_ZH.md) |
| 运行日志、检查日志与文件校验值 | [run.log](run.log) · [audit.log](audit.log) · [run-manifest.json](run-manifest.json) |
