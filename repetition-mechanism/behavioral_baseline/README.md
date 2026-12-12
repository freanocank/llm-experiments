# When does the model stop after one word?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We compared Qwen2.5-7B Base and Instruct on the same two requests. Each asked for just one Chinese translation, with no explanation.

| Sentence | Word to translate |
|---|---|
| She crafted a health potion from three green herbs at camp. | *craft* |
| Their support roamed mid and set up two kills. | *support* |

## Does the model need examples to start repeating?

We gave each model zero, one or eight demonstrations, using both plain text and chat. That gave us 24 answers. Instruct reached the 1,024-token limit on all six plain prompts, even without demonstrations. It gave one translation and stopped on all six chat prompts. Base sometimes copied the instruction itself in chat.

[Compare the 24 answers](analysis/README.md) or open the [length charts](figures/README.md). Each answer links to its prompt, continuation and stopping record.

## Could one sentence in the chat template explain the difference?

The template introduces the model as a helpful assistant. We kept the eight examples and added that introduction to the plain prompt. Instruct still continued. We then cleared the text of the system message in chat, leaving the message itself in place. Instruct still stopped on both questions.

The [16-response comparison](docs/README.md) shows exactly what each model saw. Eight runs repeated earlier conditions. Four additional short checks tested the decoding software. The [original report in Chinese](system_prompt_crossover_20260919/主四组复验与交叉对照_报告.md) and [run directory](system_prompt_crossover_20260919/README.md) contain the detailed records.

## Records from the first experiment

- [Run files](experiment/README.md) · [Results table in Chinese](experiment/results_table.md) · [Evidence archive](evidence_package_20260919/README.md)
- [Analysis scripts](scripts/README.md) · [Early comparisons and drafts](source/README.md) · [Delivery manifest](DELIVERY_MANIFEST.json)

The [mechanism study](../mechanism_study/README.md) picks up at the moment the model finishes writing 制作 (“make”).

[Original 24-response report in Chinese](docs/行为实验总览.md) · [Why the model kept writing](../README.md)
