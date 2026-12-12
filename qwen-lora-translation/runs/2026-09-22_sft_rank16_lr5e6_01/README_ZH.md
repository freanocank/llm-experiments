# 监督微调对照，秩为 16，学习率为 5 × 10⁻⁶

[English](README.md) | 中文

<!-- directory-readme: v1 -->

秩决定 LoRA 小矩阵的大小，学习率控制每次更新的幅度。这组用同样的 1,006 条译例训练一轮，选中第 1,006 步。比较不同设置时要看同一批验证句。

- [核对运行状态和文件清单](run-manifest.json)
- [输入与程序配置](inputs/README_ZH.md)
- [本次输出](outputs/README_ZH.md)
- [结果与检查项](outputs/result.json)
- [原始运行日志](logs/README_ZH.md)
- [保存了哪一步的参数](../../adapters/2026-09-22_sft_rank16_lr5e6_01/README_ZH.md)
- [查看验证结果与对照](../../reports/sft-ablation-2026-09-22/README_ZH.md)

[返回上一级](../README_ZH.md)
