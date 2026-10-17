# 提示词

[English](README.md) | 中文

<!-- directory-readme: v1 -->

只在验证集上调提示词，随后冻结文本与分词结果。当前模板用于训练及输入条件 0；条件 1 为所有系统加入相同的冻结项目资料，其渲染模板尚未准备。见[矩阵](../configs/comparison_arms.json)。

- [translation_v1.json](translation_v1.json) — 翻译消息提案与 chat template 开关

[上一级](../README_ZH.md)

- [translation_shared_v1.json](translation_shared_v1.json) — 冻结的条件1渲染约定与统一system指令。
