# Qwen2.5-7B Instruct · plain · 逐条核对 support

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

> Their support roamed mid and set up two kills.

| 输入条件 | 模型实际生成的第一行 | 「辅助」减「支持」的分数 |
|---|---|---:|
| game_s0_everyday | 辅助位 | 1.75 |
| game_s0_balanced | 辅助 | 5.375 |

第一行给日常示例，第二行把部分示例换成游戏用法，原句保持不动。读 gen_first_line 看真实回答，读 first.margin 看两个指定候选的分差。再查 stop_reason 判断回答有没有被截断。

| 数据 | 行数 | 启动 | 配置 | 进度 | 日志 | 检查 |
|---|---:|---|---|---|---|---|
| [observations](observations.jsonl) | 140 | [launch](observations.launch.json) | [run](observations.run.json) | [status](observations.status.json) | [log](observations.log) | [checks](observations.checks.json) |
| [patches](patches.jsonl) | 48 | [launch](patches.launch.json) | [run](patches.run.json) | [status](patches.status.json) | [log](patches.log) | [checks](patches.checks.json) |
