# When does the model stop after one word?

English | [中文](README_ZH.md) · [Repetition](../README.md) / `behavioral_baseline/`

<!-- directory-readme: v1 -->

**The same two translation tasks produced very different answer lengths.** We asked Qwen2.5-7B-Instruct for a single word with zero, one or eight examples. It hit the 1,024-token limit on all six plain-text prompts and stopped after one word on all six chat prompts.

## Two experiments

- **First 24 answers.** [`analysis/`](analysis/README.md) links each answer to its prompt and stopping record. [`figures/`](figures/README.md) compares their lengths. See [`experiment/`](experiment/README.md) for the underlying data and the [results table in Chinese](experiment/results_table.md).
- **Next 16 answers.** [`system_prompt_crossover_20260919/`](system_prompt_crossover_20260919/README.md) tests whether the system message or the chat format mattered. Eight prompts repeated earlier conditions.
- **Methods and records.** [`docs/`](docs/README.md) explains the follow-up and links to the [original report in Chinese](docs/行为实验总览.md). [`source/`](source/README.md) holds earlier drafts. [`scripts/`](scripts/README.md) has the checks. See also [`evidence_package_20260919/`](evidence_package_20260919/README.md) and the [delivery manifest](DELIVERY_MANIFEST.json).

## Did the Base model behave the same way?

| Sentence | Word to translate |
|---|---|
| She crafted a health potion from three green herbs at camp. | *craft* |
| Their support roamed mid and set up two kills. | *support* |

The first experiment crossed two words, two models, two prompt formats and three example counts. That gave us 24 answers. In chat, Base sometimes repeated the instruction itself.

## Could one sentence in the chat template explain the difference?

The template introduces the model as a helpful assistant. We kept the eight examples and added that introduction to the plain prompt. Instruct still continued. We then cleared the text of the system message in chat, leaving the message itself in place. Instruct still stopped on both questions.

The [16-response comparison](docs/README.md) shows exactly what each model saw. Eight runs repeated earlier conditions. Four additional short checks tested the decoding software. The [original report in Chinese](system_prompt_crossover_20260919/主四组复验与交叉对照_报告.md) and [run directory](system_prompt_crossover_20260919/README.md) contain the detailed records.

The [mechanism study](../mechanism_study/README.md) picks up at the moment the model finishes writing 制作 (“make”).
