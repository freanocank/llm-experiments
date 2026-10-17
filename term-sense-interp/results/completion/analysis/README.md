# analysis — Derived metrics, analyses and summary tables

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Derived metrics, analyses and summary tables.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [build_review.py](build_review.py) — Script; purpose quoted from its module description above..

- [paired_recomputed.csv](paired_recomputed.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `source`, `metric`, `comparison`, `n_paired_terms`, `mean_difference`, `median_difference`.

- [recompute.py](recompute.py) — Script; purpose quoted from its module description above..

- [recompute.stdout.txt](recompute.stdout.txt) — Saved standard output.

- [review30_ai_v1.csv](review30_ai_v1.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `case_id`, `term`, `sentence`, `everyday_candidate`, `gaming_candidate`, `generation`.

- [review30_ai_v1.json](review30_ai_v1.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `review_type`, `scope`, `source_sha256`, `key_sha256`, `counts`, `extra_lines_count`.

- [review30_ai_v1.md](review30_ai_v1.md) — Explanatory, analytical or historical document; consult its directory and text.

- [verification.json](verification.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `source_hashes`, `candidate_checks`, `existing_summary_tables_match`, `excluded_terms`, `analysis_script_sha256`.

- [结果解读.md](%E7%BB%93%E6%9E%9C%E8%A7%A3%E8%AF%BB.md) — Explanatory, analytical or historical document; consult its directory and text.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
