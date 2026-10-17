# Prompts

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Freeze the final prompt and its tokenization after validation-only development. The existing template is for training and input condition 0. Condition 1 adds the same frozen project assets to every system; its renderer is not yet prepared. See the [matrix](../configs/comparison_arms.json).

- [translation_v1.json](translation_v1.json) — Proposed translation messages and chat-template switches

[Parent](../README.md)

- [translation_shared_v1.json](translation_shared_v1.json) — Frozen condition-1 renderer and identical shared system instruction.
