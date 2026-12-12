# Does the model stop after translating the word?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Use the same 20 terms, three game sentences per term and two example sets. Each of the four combinations saw the same 120 tasks. Compare ordinary text with chat formatting separately for each model, counting only the first 32 generated tokens.

| Model and input | Reached the end marker | Added lines |
|---|---:|---:|
| Base · plain | 0/120 | 120/120 |
| Base · chat | 0/120 | 120/120 |
| Instruct · plain | 3/120 | 118/120 |
| Instruct · chat | 120/120 | 6/120 |

Instruct with chat formatting stopped every time, yet six answers contained additional lines. Stopping and following the one-line request differ. Neither establishes translation quality.

The 120 Base/chat answers filled in the missing combination. The other three groups reused earlier records. The first 32 tokens of longer runs are part of the same answer. The [six extended examples](../article_longgen_20260918/README.md) and two Base/chat examples explain the eight rows in the report’s second table.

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
