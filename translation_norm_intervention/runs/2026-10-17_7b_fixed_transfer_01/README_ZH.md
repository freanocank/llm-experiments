# 7B 验证组只缩放目标词时，两处改动都出在 palm

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

只缩放目标词时，在原来的 24 句验证题中，第 7 层乘 0.5、第 3 层乘 2 各改变 1 条回答。一处从「棕榈」变成「棕榈树」，另一处从「手掌」变成「掌心」。都保留了原来的词义。这里只复测 1.5B 选出的两个条件，无法据此比较两个模型在其他层的表现。

60 条原始回答、120 条缩放目标词的回答和 96 条改动其他位置的对照，共 276 条。程序另做了 5,468 项检查。

复用先前的 60 句，没有新增独立样本或人工盲评。[比较三项实验](../../extension_reports/2026-10-17/README_ZH.md)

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
