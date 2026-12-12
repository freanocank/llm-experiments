# D 组用 COMET 做了 10 组短测试

[English](README.md) | 中文

<!-- directory-readme: v1 -->

沿用监督微调的参数，候选多样性在奖励中的权重为 0.2。每组针对同一条原文生成四个候选译文，再用各自的分数决定更新方向。第 10 组保存了参数。这次只验证训练流程，不能用它评价翻译质量。

- [核对运行状态和文件清单](run-manifest.json)
- [输入与程序配置](inputs/)
- [本次输出](outputs/)
- [结果与检查项](outputs/result.json)
- [原始运行日志](logs/)
- [保存了哪一步的参数](../../adapters/2026-09-22_grpo_smoke_d_01/README_ZH.md)

[返回上一级](../README_ZH.md)
