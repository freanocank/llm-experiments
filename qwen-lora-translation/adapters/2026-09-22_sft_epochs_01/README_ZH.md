# 参数记录 · 反复看同一批译例有帮助吗？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

同一批 1,006 条译例训练四轮，每轮结束时做验证。第一轮的验证损失最低，选中第 1,006 步。它与早先第一轮的 248 个适配器张量逐一相同。

公开目录列出保存点及配置。权重文件仅存本地，单靠配置无法加载这次训练的模型。

- [查看训练过程和运行状态](../../runs/2026-09-22_sft_epochs_01/README_ZH.md)
- [保存与选用记录](selection.json)
- [epoch-01-step-1006](epoch-01-step-1006/)
- [epoch-02-step-2012](epoch-02-step-2012/)
- [epoch-03-step-3018](epoch-03-step-3018/)
- [epoch-04-step-4024](epoch-04-step-4024/)

[返回上一级](../README_ZH.md)
