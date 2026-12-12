# 从「叶片」到「叶子」，从「枣」到「苹果」

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

原文说这棵棕榈树的叶子很大。把目标词的向量缩小一半，译文从「高大的棕榈树，叶片很大。」变成「高大的棕榈树，叶子很大。」大意没变。另一句里，放大向量却把 *date* 从「枣」改成了「苹果」。

这两种变化在统计表里各记一次。原验证组的 24 句中，第 7 层乘 0.5 后有 14 句改了文字，第 3 层乘 2 后有 11 句改了文字。

## 记录和检查方法

这次去掉方括号，重新定位源词，最多生成 96 个词元。60 条原始回答、120 条目标词干预和 96 条其他位置的对照，共 276 条记录、3,044 项检查。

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
