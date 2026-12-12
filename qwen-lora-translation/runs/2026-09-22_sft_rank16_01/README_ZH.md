# 秩提高到 16

[English](README.md) | 中文

<!-- directory-readme: v1 -->

把秩从 8 提到 16，适配器的可训练参数从约 812 万增加到约 1,623 万。学习率仍为 1 × 10⁻⁵。用 1,006 条译例训练一轮后，验证损失为 1.34263。随后用这一版翻译了 200 条验证文本。

- [核对运行状态和文件清单](run-manifest.json)
- [输入与程序配置](inputs/)
- [本次输出](outputs/)
- [结果与检查项](outputs/result.json)
- [原始运行日志](logs/)
- [保存了哪一步的参数](../../adapters/2026-09-22_sft_rank16_01/README_ZH.md)
- [查看验证结果与对照](../../reports/sft-ablation-2026-09-22/README_ZH.md)

[返回上一级](../README_ZH.md)
