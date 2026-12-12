# 恢复时用的向量取对了吗？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

重新计算 60 句未受干预的向量，全部与恢复时使用的值一致。只处理输入，没有生成新译文。

5,917 项检查还核对了生成第一词元前的分数，它们与[恢复实验](../../runs/2026-10-17_geometry_restoration_01/README_ZH.md)和[早先的 1.5B 实验](../../runs/2026-10-17_radial_marked_cpu_fp32_03/README_ZH.md)都一致。[最终日志的保存过程](../../extension_reports/2026-10-17/donor-manifest-finalization.json)另有记录。

[逐条记录](results.jsonl) · [结果](summary.json) · [实验方案](frozen/protocol.json) · [事先登记的重算方案](frozen/predeclared-plan.json)

[检查汇总](technical-checks.json) · [检查明细](technical-checks.jsonl) · [状态](status.json) · [环境](runtime.json)

[日志](run.log) · [文件清单](run-manifest.json) · [本地数组](arrays/README_ZH.md)

[返回排查记录](../README_ZH.md)
