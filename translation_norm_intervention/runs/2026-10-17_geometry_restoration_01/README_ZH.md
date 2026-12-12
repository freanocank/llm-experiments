# 把向量换回去，能找回原来的译词吗？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

在源词位置把整个向量换回去，两种缩放下各 60 句都回到原输出。只恢复长度时，仍有 8 句和 4 句与原输出不同。只恢复方向时，分别有 11 句和 12 句不同。换到提示末尾操作，结果也变了。

先列第 7 层乘 0.5，再列第 3 层乘 2。60 条基线、960 条局部恢复和 48 条末层对照，共 1,068 条记录、24,020 项检查。[另一次重算](../../diagnostics/2026-10-17_restoration_donor_replay_01/README_ZH.md)核实了替换所用的向量。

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
