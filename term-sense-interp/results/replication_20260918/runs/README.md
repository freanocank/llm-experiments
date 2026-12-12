# Follow the same 20 terms across five settings

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

In each setting we tested 20 terms. Each term appeared in one everyday sentence and three game sentences. Each game sentence came with two sets of examples. That made 140 observations per setting. We also ran 48 interventions per setting on *craft*, *kite* and *support*. The five runs together contain 700 observations and 240 interventions.

## What happened to *support*?

All five runs used the same sentence about a player roaming mid. Compare the first two answer columns to see what happened when we replaced four everyday examples with game examples. For the final column we returned to the everyday examples and replaced a state at the answer position using each of two other game sentences in turn.

| Model and format | Everyday examples | Mixed examples | Two same-term state replacements |
|---|---|---|---|
| [Qwen2.5-7B Base, plain text](qwen7b_base_plain/README.md) | 支持 | 辅助 | Both produced 辅助 |
| [Qwen2.5-7B Instruct, plain text](qwen7b_instruct_plain/README.md) | 辅助位 | 辅助 | Both kept 辅助位 |
| [Qwen2.5-7B Instruct, chat](qwen7b_instruct_chat/README.md) | 支持 | 辅助 | Both produced 辅助 |
| [Qwen2.5-14B Base, plain text](qwen14b_base_plain/README.md) | 支持 | 辅助 | Both kept 支持 |
| [Yi-1.5-9B Base, plain text](yi9b_base_plain/README.md) | 支持 | 辅助 | Both produced 辅助 |

支持 means “help” in general. Both 辅助 and 辅助位 can name the support role. The plain-text Instruct answer already fit the sentence.

Compare the two Instruct rows to study formatting. Compare Qwen2.5-7B Base and Instruct on plain text to hold the format fixed. Because raw scores can have different scales across models, the [report](../FINAL_REPORT.md) measures how scores changed within each setting.
