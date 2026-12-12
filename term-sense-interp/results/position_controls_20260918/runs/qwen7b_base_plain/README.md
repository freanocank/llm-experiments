# Qwen2.5-7B Base · Where did *support* change?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

> Their support roamed mid and set up two kills.

| Input condition | First line | Score for 辅助 minus score for 支持 |
|---|---|---:|
| game_s0_everyday | 支持 | -4.875 |

The baseline answer was 支持 (“help”). Two other game sentences prompted 辅助 (“the support player”). We tried copying a vector from each of those runs at two positions and two layers, giving eight tests. Only the two swaps at the answer position after block 25 produced 辅助.

To check the eight results, find *support* in `patches.jsonl` and compare `position_name`, `block` and `gen_first_line`. The score column above compares the two proposed openings. The first line shows what the model wrote.

| Records | Rows | Launch | Configuration | Status | Log | Checks |
|---|---:|---|---|---|---|---|
| [observations](observations.jsonl) | 80 | [launch](observations.launch.json) | [run](observations.run.json) | [status](observations.status.json) | [log](observations.log) | [checks](observations.checks.json) |
| [patches](patches.jsonl) | 960 | [launch](patches.launch.json) | [run](patches.run.json) | [status](patches.status.json) | [log](patches.log) | [checks](patches.checks.json) |
