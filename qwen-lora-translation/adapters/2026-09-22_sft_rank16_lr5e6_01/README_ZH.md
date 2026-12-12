# 参数记录 · 监督微调对照，秩为 16，学习率为 5 × 10⁻⁶

[English](README.md) | 中文

<!-- directory-readme: v1 -->

秩决定 LoRA 小矩阵的大小，学习率控制每次更新的幅度。这组用同样的 1,006 条译例训练一轮，选中第 1,006 步。比较不同设置时要看同一批验证句。

公开目录列出保存点及配置。权重文件仅存本地，单靠配置无法加载这次训练的模型。

- [查看训练过程和运行状态](../../runs/2026-09-22_sft_rank16_lr5e6_01/README_ZH.md)
- [保存与选用记录](selection.json)
- [step-0250](step-0250/README_ZH.md)
- [step-0500](step-0500/README_ZH.md)
- [step-0750](step-0750/README_ZH.md)
- [step-1000](step-1000/README_ZH.md)
- [step-1006](step-1006/README_ZH.md)

[返回上一级](../README_ZH.md)
