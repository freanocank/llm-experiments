# What does the translator see?

English | [中文](README_ZH.md) · [Game translation](../README.md) / `prompts/`

<!-- directory-readme: v1 -->

The user message includes the English passage, the game module and any context available in English. The system instruction asks for the Simplified Chinese translation alone, with all numbers, tags and placeholders intact. If the source contains `{player}`, for example, both the assembled prompt and the translation should contain that exact string.

| Condition | Additional information | How to check |
|---|---|---|
| Direct translation | No project glossary | The [base proposal](translation_v1.json) shows fields and thinking settings. Check frozen run inputs for the actual version. |
| Shared project guidance | The same instruction plus 17 candidate terms and three style conventions, with no full-sentence examples | [Frozen template](translation_shared_v1.json) and [exact suffix](../resources/shared-project-assets-20260922/prompt_suffix.txt) |

We drew the guidance exclusively from the first 1,006 supervised examples and kept alternative translations for some terms. The project team has not approved this glossary. We added the guidance only for the prompt comparison. Use the [run inputs](../runs/README.md) to identify what a system actually received and the [comparison design](../configs/comparison_arms.json) to see what was planned.
