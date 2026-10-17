# evidence — Integrity inventory of sealed files

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Integrity inventory of sealed files.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [candidate_boundary_preflight.json](candidate_boundary_preflight.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `dataset_sha256`, `n_continuations`, `empty`, `min_tokens`, `max_tokens`, `errors`.

- [candidate_score_equivalence.json](candidate_score_equivalence.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `passed`, `max_abs_error`, `fields`, `rows`, `reference`, `candidate`.

- [final_acceptance.json](final_acceptance.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `accepted_at`, `planned_jobs`, `complete_jobs`, `failed_jobs`, `missing_jobs`, `planned_result_units`.

- [final_source_index.json](final_source_index.json) — Structured configuration/support record; field meanings are not guessed from the name.

- [freegen_coverage.json](freegen_coverage.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `old_keys`, `new_keys`, `intersection`, `union`, `expected`, `complete`.

- [frozen_input_hash_check.json](frozen_input_hash_check.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `source_dataset`, `old_result`, `frozen_file`.

- [heartbeat_latest.json](heartbeat_latest.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `checked_at`, `state`, `complete_jobs`, `verified_jobs`, `failed_jobs`, `missing_jobs`.

- [historical_hash_check.json](historical_hash_check.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `checked_at`, `changed`, `n_files`.

- [historical_hashes.json](historical_hashes.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `data/processed/dataset.jsonl`, `results/baseline/exp224-05b.jsonl`, `results/baseline/exp224-14b-cond7.jsonl`, `results/baseline/exp224-7b-cond7.jsonl`, `results/baseline/exp224-7b-instruct-cond7.jsonl`, `results/baseline/exp224-7b.jsonl`.

- [independent_verification.json](independent_verification.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `checked_at`, `jobs`, `verified`, `planned`, `failed_verification`.

- [score-05b-v1-selected-logits.json](score-05b-v1-selected-logits.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `max_error`, `dtype`.

- [score-14b-v1-selected-logits.json](score-14b-v1-selected-logits.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `max_error`, `dtype`.

- [score-15b-v1-selected-logits.json](score-15b-v1-selected-logits.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `max_error`, `dtype`.

- [score-7b-v1-selected-logits.json](score-7b-v1-selected-logits.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `max_error`, `dtype`.

- [score-smoke-candidate-selected-logits.json](score-smoke-candidate-selected-logits.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `max_error`, `dtype`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
