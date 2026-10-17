# analysis — Behavioral metrics, article excerpts and checks for the example-count ablation

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Behavioral metrics, article excerpts and checks for the example-count ablation.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [interpretation.json](interpretation.json) — Findings, case comparisons and conclusions assembled by reading saved outputs. Fields include: `review_method`, `main_findings`, `case_comparisons`, `semantic_discussion`, `conclusions`.

- [layout_validation.json](layout_validation.json) — Saved validation checks/results, not a newly executed validation. Fields include: `browser`, `main_article_opened`, `widths_checked`, `horizontal_overflow_detected`, `images_loaded`, `images_expected`.

- [manuscript_excerpts.json](manuscript_excerpts.json) — Links between article excerpts and the source generations.

- [manuscript_validation.json](manuscript_validation.json) — Saved validation checks/results, not a newly executed validation. Fields include: `article_sha256`, `appendix_sha256`, `experiment_output_sha256`, `old_short_counts`, `excerpt_count`, `all_excerpts_exact`.

- [metric_algorithm_check.json](metric_algorithm_check.json) — Synthetic-sequence checks of the repetition algorithm against a reference implementation. Fields include: `passed`, `seed`, `synthetic_sequences`, `reference`.

- [migration.json](migration.json) — Pre/post-move paths, file counts and byte-integrity records. Fields include: `from`, `to`, `source_removed`, `file_count`, `all_file_hashes_identical`, `file_sha256`.

- [output_review.md](output_review.md) — Review view with repetitive passages collapsed; raw outputs are stored separately.

- [实验报告.md](%E5%AE%9E%E9%AA%8C%E6%8A%A5%E5%91%8A.md) — Design, metrics, full results and limits of the 0/1/8-example ablation.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
