# Which table contains the number I need?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Candidate scores use the supplied translation as a continuation. Layer readouts compare the initial tokens at selected stages in the model. Literal matching asks whether a generated first line equals a candidate. A synonym may miss both candidates even when it fits the sentence.

### Candidate scores by condition

[candidate_scores.csv](candidate_scores.csv) · [paired_condition_differences.csv](paired_condition_differences.csv) · [primary_readout.csv](primary_readout.csv)

### Layer curves and intervention summaries

[lens_curves.csv](lens_curves.csv) · [patching.json](patching.json)

### First-line matching and per-word records

[freegen_literal_v2.json](freegen_literal_v2.json) · [wordlevel_exp224-7b.literal-v2.jsonl](wordlevel_exp224-7b.literal-v2.jsonl) · [wordlevel_exp224.literal-v2.jsonl](wordlevel_exp224.literal-v2.jsonl)
