# What changes when the same task is formatted as chat?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Two tasks ask for *craft* in a potion-making sentence and *support* in a team role. Both studies compare Qwen2.5-7B Base with Instruct. They preserve complete outputs including extra examples and stop tokens. See the [comparison of both studies (Chinese)](docs/行为实验总览.md).

## 1. Vary the number of examples

Two words × two models × two formats × three example counts (0, 1, 8) produced 24 outputs. Instruct reached the 1,024-token limit on all six plain prompts. It gave a single translation and stopped on all six chat prompts. Base behaved differently.

- [Inputs and generated outputs](experiment/README.md) · [All 24 outcomes](experiment/results_table.md) · [Evidence package](evidence_package_20260919/README.md)
- [Output analysis](analysis/README.md) · [Length by word](figures/README.md) · [Run and verification scripts](scripts/README.md)
- [Original comparisons and old drafts](source/README.md) · [Delivery record](DELIVERY_MANIFEST.json)

## 2. Separate system text from the chat format

Keep the eight examples fixed. Add the assistant introduction to the plain prompt or clear it from the chat prompt. On both tasks Instruct still continued in plain text and stopped in chat. Clearing the text left the system message itself in place.

The [replication report (Chinese)](system_prompt_crossover_20260919/主四组复验与交叉对照_报告.md) covers 16 outputs including 8 repeats of older conditions. Four short prefix checks tested the implementation separately. Use the [batch directory](system_prompt_crossover_20260919/README.md) for records and the [interpretation guide](docs/README.md) for caveats.

See the [internal interventions](../mechanism_study/README.md) for the next-token decision after 制作 (make).

[Back to the parent guide](../README.md)
