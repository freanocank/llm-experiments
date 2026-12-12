# Qwen2.5-7B Instruct · plain · Translating *support*

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

> Their support roamed mid and set up two kills.

| Input condition | First line | Score for 辅助 minus score for 支持 |
|---|---|---:|
| game_s0_everyday | 辅助位 | 1.75 |
| game_s0_balanced | 辅助 | 5.375 |

Both 辅助位 and 辅助 refer to the player role. Changing the examples shortened the wording. The score compares the opening token 辅助 with 支持 (“help”), so it treats both role labels alike. Copying in a state from either of two other game sentences left the original 辅助位 intact. The [chat version](../qwen7b_instruct_chat/README.md) began with a different answer.

In `observations.jsonl`, `gen_first_line` gives the answer and `first.margin` gives the difference between the two candidate scores. In `patches.jsonl`, look for `support` with `patch.kind` set to `same_game`. The `stop_reason` field records whether a length limit cut the response short.

| Records | Rows | Launch | Configuration | Status | Log | Checks |
|---|---:|---|---|---|---|---|
| [observations](observations.jsonl) | 140 | [launch](observations.launch.json) | [run](observations.run.json) | [status](observations.status.json) | [log](observations.log) | [checks](observations.checks.json) |
| [patches](patches.jsonl) | 48 | [launch](patches.launch.json) | [run](patches.run.json) | [status](patches.status.json) | [log](patches.log) | [checks](patches.checks.json) |
