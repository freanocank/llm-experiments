# Does the model stop after translating the word?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

We gave Qwen2.5-7B Base and Instruct the same 120 tasks in two formats. Each task came from one of 20 terms, three game sentences per term and two sets of examples. We counted end markers and extra lines within the first 32 generated tokens.

| Model and input | Reached the end marker | Added lines |
|---|---:|---:|
| Base · plain | 0/120 | 120/120 |
| Base · chat | 0/120 | 120/120 |
| Instruct · plain | 3/120 | 118/120 |
| Instruct · chat | 120/120 | 6/120 |

With the chat template, Instruct reached an end marker every time. Six responses still had extra lines before that marker. A reviewer checking the one-line instruction would flag those six and judge the meaning of the translations separately.

We generated 120 new responses for Base with a chat template and reused earlier records for the other three groups. For longer responses we counted the first 32 tokens of the same run. The [six extended examples](../article_longgen_20260918/README.md) and two more from Base with chat formatting make up the eight rows of the second table.

### Report and counts

[REPORT.md](REPORT.md) · [summary.json](summary.json)

### Within 32 tokens and beyond

[long_examples.jsonl](long_examples.jsonl) · [short_comparison.jsonl](short_comparison.jsonl)

### New Base/chat answers

[base_chat_observations.jsonl](base_chat_observations.jsonl)

### Inputs and design

[frozen](frozen) · [plan.json](plan.json)

### Code and execution evidence

[analysis.log](analysis.log) · [code](code/README.md) · [run.log](run.log) · [status.json](status.json)
