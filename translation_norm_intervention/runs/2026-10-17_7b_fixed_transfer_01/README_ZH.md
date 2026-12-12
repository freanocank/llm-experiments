# 7B 给 palm 换了两种说法

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

我们让 7B 翻译原来的 24 句验证题，沿用 1.5B 实验选出的两种设置。只改目标词的向量时，每种设置各让模型改了一次译词，两次恰好都是 *palm*。

| 英文原句 | 原译 | 改动 | 新译 |
|---|---|---|---|
| A coconut grew at the top of the palm. | 棕榈 | 第 7 层乘 0.5 | 棕榈树 |
| The coin rested in her open palm. | 手掌 | 第 3 层乘 2 | 掌心 |

椰子长在树上，硬币放在手里。两次换了说法，*palm* 指的东西都没变。

## 记录和检查方法

60 条原始回答、120 条缩放目标词的回答和 96 条改动其他位置的对照，共 276 条记录。程序另做了 5,468 项检查。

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
