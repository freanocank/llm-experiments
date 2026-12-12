# Qwen2.5-7B Instruct · chat · Translating *support*

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

> Their support roamed mid and set up two kills.

| Input condition | First line | Score for 辅助 minus score for 支持 |
|---|---|---:|
| game_s0_everyday | 支持 | -1.75 |
| game_s0_balanced | 辅助 | 2.75 |

With the chat template, everyday examples elicited 支持 (“help”) and mixed examples elicited 辅助 (“the support player”). Keeping the original examples and swapping in states from two other game sentences also produced 辅助, with gaps of +2.0 and +1.25. Compare the [plain-text run](../qwen7b_instruct_plain/README.md), where the initial answer already named the role.

In `observations.jsonl`, `gen_first_line` gives the answer and `first.margin` gives the difference between the two candidate scores. In `patches.jsonl`, look for `support` with `patch.kind` set to `same_game`. The `stop_reason` field records whether a length limit cut the response short.

| Records | Rows | Launch | Configuration | Status | Log | Checks |
|---|---:|---|---|---|---|---|
| [observations](observations.jsonl) | 140 | [launch](observations.launch.json) | [run](observations.run.json) | [status](observations.status.json) | [log](observations.log) | [checks](observations.checks.json) |
| [patches](patches.jsonl) | 48 | [launch](patches.launch.json) | [run](patches.run.json) | [status](patches.status.json) | [log](patches.log) | [checks](patches.checks.json) |
