# 打开 TF32 后，第 47 组超出了误差上限

[English](README.md) | 中文

<!-- directory-readme: v1 -->

重新加载最初的监督微调参数，拿 C 组第 47 条原文的四个候选译文，分别按生成时和训练时的算法重算分数。两种算法的最大绝对差约为 0.076092，超过事先定下的 0.05 上限。

- [核对运行状态和文件清单](run-manifest.json)
- [输入与程序配置](inputs/)
- [本次输出](outputs/)
- [结果与检查项](outputs/result.json)
- [原始运行日志](logs/)
- [同一条记录切换 TF32 后的结果](../2026-09-22_grpo_precision_audit_02/README_ZH.md)

[返回上一级](../README_ZH.md)
