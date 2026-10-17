# summaries — Sub-batch or supporting material for the owning experiment; see its local file descriptions

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Sub-batch or supporting material for the owning experiment; see its local file descriptions.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [candidate_scores.csv](candidate_scores.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `source`, `condition`, `metric`, `n`, `mean`, `positive_fraction`.

- [freegen_literal_v2.json](freegen_literal_v2.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `freegen_freegen-14bi.jsonl`, `freegen_completion-14bi-missing1353-v1.jsonl`.

- [lens_curves.csv](lens_curves.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `source`, `condition`, `layer`, `n`, `mean_margin`.

- [paired_condition_differences.csv](paired_condition_differences.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `source`, `comparison`, `n_paired_terms`, `mean_difference`.

- [patching.json](patching.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `completion-7b-patch-v2.jsonl`, `completion-15b-patch-v2.jsonl`.

- [primary_readout.csv](primary_readout.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `source`, `condition`, `n`, `mean_margin`.

- [wordlevel_exp224-7b.literal-v2.jsonl](wordlevel_exp224-7b.literal-v2.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `prompt_len`, `term_end`, `cand_everyday`.

- [wordlevel_exp224.literal-v2.jsonl](wordlevel_exp224.literal-v2.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `prompt_len`, `term_end`, `n_tok_everyday`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
