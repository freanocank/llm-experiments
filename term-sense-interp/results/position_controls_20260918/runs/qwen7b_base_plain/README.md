# Qwen2.5-7B Base· support in context

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

> Their support roamed mid and set up two kills.

| Input condition | First line | Score for 辅助 minus score for 支持 |
|---|---|---:|
| game_s0_everyday | 支持 | -4.875 |

The unmodified answer was 支持. In the eight same-term tests (two sources × two positions × two layers), only the two at the answer position in block 25 produced 辅助. Check position_name, block and gen_first_line together.

| Records | Rows | Launch | Configuration | Status | Log | Checks |
|---|---:|---|---|---|---|---|
| [observations](observations.jsonl) | 80 | [launch](observations.launch.json) | [run](observations.run.json) | [status](observations.status.json) | [log](observations.log) | [checks](observations.checks.json) |
| [patches](patches.jsonl) | 960 | [launch](patches.launch.json) | [run](patches.run.json) | [status](patches.status.json) | [log](patches.log) | [checks](patches.checks.json) |
