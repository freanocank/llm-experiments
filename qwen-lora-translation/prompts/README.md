# What does the translator see?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The user message supplies a module, source-side context and English source text. The system asks for Simplified Chinese only, preserving numbers, tags and placeholders. For example, a literal `{player}` in the inserted source must survive template substitution unchanged.

| Condition | Additional information | How to check |
|---|---|---|
| Direct translation | No project glossary | The [base proposal](translation_v1.json) shows fields and thinking settings. Check frozen run inputs for the actual version. |
| Shared project guidance | The same instruction plus 17 candidate terms and three style conventions, with no full-sentence examples | [Frozen template](translation_shared_v1.json) and [exact suffix](../resources/shared-project-assets-20260922/prompt_suffix.txt) |

The guidance came only from the first 1,006 supervised examples. It retains variants and lacks project-team approval. Training excluded this suffix. Use the [run inputs](../runs/README.md) to identify what a system actually received and the [comparison design](../configs/comparison_arms.json) to see what was planned.

[Back to the translation study](../README.md)
