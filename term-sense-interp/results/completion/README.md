# completion — Completed missing measurements, verification and mechanism analyses

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Completed missing measurements, verification and mechanism analyses.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- [analysis/](analysis/README.md) — Derived metrics, analyses and summary tables.

- [code/](code/README.md) — Execution and analysis code for this batch.

- [evidence/](evidence/README.md) — Integrity inventory of sealed files.

- [frozen/](frozen) — Frozen inputs, plans or execution code.

- [interpretability/](interpretability/README.md) — Sub-batch or supporting material for the owning experiment; see its local file descriptions.

- [logs/](logs/README.md) — Sub-batch or supporting material for the owning experiment; see its local file descriptions.

- [saved_wordlevel_rejudged/](saved_wordlevel_rejudged/README.md) — Sub-batch or supporting material for the owning experiment; see its local file descriptions.

- [summaries/](summaries/README.md) — Sub-batch or supporting material for the owning experiment; see its local file descriptions.

## Files in this directory

- [FINAL_REPORT.md](FINAL_REPORT.md) — Report for the owning batch; scope and limitations are stated in its text.

- [REPORT.md](REPORT.md) — Report for the owning batch; scope and limitations are stated in its text.

- [finalize.py](finalize.py) — Python utility; inspect the code to establish its specific role.

- [freegen_14bi_combined_view.literal-v2.jsonl](freegen_14bi_combined_view.literal-v2.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `cand_everyday`, `cand_gaming`, `gen`.

- [plan.json](plan.json) — Run configuration, conditions and input sources.

- [rejudge_saved_wordlevel.py](rejudge_saved_wordlevel.py) — Python utility; inspect the code to establish its specific role.

- [score-05b-v1.jsonl](score-05b-v1.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `cand_everyday`, `cand_gaming`, `everyday_logprobs`, `everyday_token_ids`.

- `score-05b-v1.lock` — Runtime lock, not an experiment result.

- [score-05b-v1.run.json](score-05b-v1.run.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`.

- [score-14b-v1.jsonl](score-14b-v1.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `cand_everyday`, `cand_gaming`, `everyday_logprobs`, `everyday_token_ids`.

- `score-14b-v1.lock` — Runtime lock, not an experiment result.

- [score-14b-v1.run.json](score-14b-v1.run.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`.

- [score-15b-v1.jsonl](score-15b-v1.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `cand_everyday`, `cand_gaming`, `everyday_logprobs`, `everyday_token_ids`.

- `score-15b-v1.lock` — Runtime lock, not an experiment result.

- [score-15b-v1.run.json](score-15b-v1.run.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`.

- [score-7b-v1.jsonl](score-7b-v1.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `cand_everyday`, `cand_gaming`, `everyday_logprobs`, `everyday_token_ids`.

- `score-7b-v1.lock` — Runtime lock, not an experiment result.

- [score-7b-v1.run.json](score-7b-v1.run.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`.

- [score-smoke-candidate.jsonl](score-smoke-candidate.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `cand_everyday`, `cand_gaming`, `everyday_logprobs`, `everyday_token_ids`.

- `score-smoke-candidate.lock` — Runtime lock, not an experiment result.

- [score-smoke-candidate.run.json](score-smoke-candidate.run.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`.

- [status.json](status.json) — Progress/status snapshot for its owning batch. Fields include: `state`, `supervisor_pid`, `started_at`, `jobs`, `model_serial`, `no_dsh`.

- `supervisor.lock` — Runtime lock, not an experiment result.

- [verify_results.py](verify_results.py) — Script; purpose quoted from its module description above..

- [wordlevel_completion-score-smoke-reference.jsonl](wordlevel_completion-score-smoke-reference.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `shift_type`, `prompt_len`, `term_end`, `cand_everyday`.

- `wordlevel_completion-score-smoke-reference.lock` — Runtime lock, not an experiment result.

- [wordlevel_completion-score-smoke-reference.run.json](wordlevel_completion-score-smoke-reference.run.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
