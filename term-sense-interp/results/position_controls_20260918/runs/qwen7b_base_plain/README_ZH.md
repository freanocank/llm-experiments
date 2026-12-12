# Qwen2.5-7B Base · 逐条核对 support

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

> Their support roamed mid and set up two kills.

| 输入条件 | 模型实际生成的第一行 | 「辅助」减「支持」的分数 |
|---|---|---:|
| game_s0_everyday | 支持 | -4.875 |

原回答为「支持」。两个来源、两个位置和两层组成八次同词替换，只有第 25 层回答位置的两次生成「辅助」。核对时把 position_name、block 和 gen_first_line 一起读。

| 数据 | 行数 | 启动 | 配置 | 进度 | 日志 | 检查 |
|---|---:|---|---|---|---|---|
| [observations](observations.jsonl) | 80 | [launch](observations.launch.json) | [run](observations.run.json) | [status](observations.status.json) | [log](observations.log) | [checks](observations.checks.json) |
| [patches](patches.jsonl) | 960 | [launch](patches.launch.json) | [run](patches.run.json) | [status](patches.status.json) | [log](patches.log) | [checks](patches.checks.json) |
