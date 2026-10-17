# GRPO执行队列

[English](README.md) | 中文

<!-- directory-readme: v1 -->

最多同时两个GPU任务。全部技术检查通过后才启动正式C／D／F；失败则停止队列。本队列不运行最终test。

- [plan.json](plan.json) — 启动时的代码哈希和范围。
- [state.json](state.json) — 实时任务状态。
- [events.jsonl](events.jsonl) — 启动和完成事件。

[上一级](../README_ZH.md)
