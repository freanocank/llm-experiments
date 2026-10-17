# article_factorial_20260918 — Earlier article experiment crossing model type and input format

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Earlier article experiment crossing model type and input format.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- [code/](code/README.md) — Execution and analysis code for this batch.

- [frozen/](frozen) — Frozen inputs, plans or execution code.

## Files in this directory

- [REPORT.md](REPORT.md) — Report for the owning batch; scope and limitations are stated in its text.

- [analysis.log](analysis.log) — Terminal output containing progress or failure evidence.

- [base_chat_observations.jsonl](base_chat_observations.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `record_id`, `term`, `condition`, `sentence`, `prompt`, `prompt_token_ids`.

- [long_examples.jsonl](long_examples.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `record_id`, `term`, `condition`, `sentence`, `prompt`, `prompt_token_ids`.

- [plan.json](plan.json) — Run configuration, conditions and input sources. Fields include: `design`, `common_eos_token_ids`, `decoder`, `long_examples_max_new_tokens`, `aggregate_max_new_tokens`, `aggregate_scope`.

- [run.log](run.log) — Terminal output containing progress or failure evidence.

- [short_comparison.jsonl](short_comparison.jsonl) — Generated text, token IDs and stop records for the earlier short-window comparison. Fields include: `variant`, `record_id`, `term`, `generated_token_ids`, `gen`, `stop_reason`.

- [status.json](status.json) — Progress/status snapshot for its owning batch. Fields include: `status`, `pid`, `updated_utc`, `completed`, `expected`, `output_sha256`.

- [summary.json](summary.json) — Summary derived from existing records. Fields include: `status`, `design`, `common_eos_token_ids`, `short_max_new_tokens`, `long_max_new_tokens`, `short_total`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
