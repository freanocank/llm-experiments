# Which table contains the number I need?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The three groups of files answer different questions.

- **Candidate scores** give the model a proposed translation and measure how likely it is to continue with that text.
- **Layer curves** track how the scores for two candidate openings change as the model processes a prompt.
- **Exact matches** count how often the model’s first line equals a candidate. A synonym can fit the sentence and still miss both lists.

### Candidate scores by condition

[candidate_scores.csv](candidate_scores.csv) · [paired_condition_differences.csv](paired_condition_differences.csv) · [primary_readout.csv](primary_readout.csv)

### Layer curves and intervention summaries

[lens_curves.csv](lens_curves.csv) · [patching.json](patching.json)

### First-line matching and per-word records

[freegen_literal_v2.json](freegen_literal_v2.json) · [wordlevel_exp224-7b.literal-v2.jsonl](wordlevel_exp224-7b.literal-v2.jsonl) · [wordlevel_exp224.literal-v2.jsonl](wordlevel_exp224.literal-v2.jsonl)
