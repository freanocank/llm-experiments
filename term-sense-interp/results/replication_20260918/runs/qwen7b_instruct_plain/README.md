# Qwen2.5-7B Instruct · plain· support in context

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

> Their support roamed mid and set up two kills.

| Input condition | First line | Score for 辅助 minus score for 支持 |
|---|---|---:|
| game_s0_everyday | 辅助位 | 1.75 |
| game_s0_balanced | 辅助 | 5.375 |

The first row uses everyday examples. The second mixes everyday and game examples while keeping the target sentence fixed. Read gen_first_line for the answer and first.margin for the two candidates. Check stop_reason for truncation.

| Records | Rows | Launch | Configuration | Status | Log | Checks |
|---|---:|---|---|---|---|---|
| [observations](observations.jsonl) | 140 | [launch](observations.launch.json) | [run](observations.run.json) | [status](observations.status.json) | [log](observations.log) | [checks](observations.checks.json) |
| [patches](patches.jsonl) | 48 | [launch](patches.launch.json) | [run](patches.run.json) | [status](patches.status.json) | [log](patches.log) | [checks](patches.checks.json) |
