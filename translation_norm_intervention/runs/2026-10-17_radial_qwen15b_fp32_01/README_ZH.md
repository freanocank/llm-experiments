# 1.5B 预跑只保存了 22 条记录

[English](README.md) | [中文](README_ZH.md) · [七次运行](../README_ZH.md)

<!-- directory-readme: v1 -->

第一条例句通过了数值检查。为比较另一种计算方式，实验在第 22 条记录后中断。随后在 [MPS 上加载模型](../../diagnostics/2026-10-17_cache_precision_qwen15b_mps_fp32_01/README_ZH.md)时进程退出，实验改回 CPU，在[新目录](../2026-10-17_radial_qwen15b_cpu_fp32_02/README_ZH.md)从头运行。两个批次的记录数不能相加。

[中断原因](status.json) · [已写入的输出](results.jsonl) · [运行清单](run-manifest.json)

在 [`frozen/`](frozen/) 里可以查[实验方案](frozen/protocol.json)和[例句](frozen/cases.jsonl)。[`traces/`](traces/) 保存了第 15 层缩放向量时的 2 份计算记录。
