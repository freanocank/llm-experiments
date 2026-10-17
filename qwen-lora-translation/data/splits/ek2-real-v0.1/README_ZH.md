# EK2 真实语料分集标识

[English](README.md) | 中文

<!-- directory-readme: v1 -->

这里只保存冻结的 ID 与统计，不复制游戏正文。完整文本在本地 prepared 包中；每个合格组只分配到一个集合。详见[处理报告](../../../reports/curation-2026-09-22/README_ZH.md)。

- [manifest.json](manifest.json)：条数、分组数、文件指纹。
- [train_sft.ids.jsonl](train_sft.ids.jsonl)：1,006 条 SFT 训练数据。
- [train_grpo.ids.jsonl](train_grpo.ids.jsonl)：1,003 条 GRPO 数据，C／D／F 共用。
- [valid.ids.jsonl](valid.ids.jsonl)：200 条验证数据。
- [test.ids.jsonl](test.ids.jsonl)：300 条普通测试数据。
- [challenge.ids.jsonl](challenge.ids.jsonl)：100 条额外挑战数据。
- [README.md](README.md)：英文导航。

[上一级](../README_ZH.md)
