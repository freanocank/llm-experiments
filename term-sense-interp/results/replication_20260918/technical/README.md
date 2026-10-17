# technical — Technical smoke runs and checks

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Technical smoke runs and checks.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- `vectors/` — Local tensor attachments omitted from normal Git clones.

## Files in this directory

- [qwen7b_smoke_inputs.jsonl](qwen7b_smoke_inputs.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `record_id`, `term`, `condition`, `sentence`, `prompt`, `cand_everyday`.

- [qwen7b_smoke_v1.checks.json](qwen7b_smoke_v1.checks.json) — Saved program-check results. Fields include: `self_margin_delta`, `self_generated_equal`, `reference_margin_delta`, `reference_top1_equal`, `technical_only`, `teacher_forced_first_logit_errors`.

- [qwen7b_smoke_v1.jsonl](qwen7b_smoke_v1.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `record_id`, `term`, `condition`, `sentence`, `prompt`, `prompt_token_ids`.

- `qwen7b_smoke_v1.lock` — Runtime lock, not an experiment result.

- [qwen7b_smoke_v1.run.json](qwen7b_smoke_v1.run.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`.

- [qwen7b_smoke_v1.status.json](qwen7b_smoke_v1.status.json) — Progress/status snapshot for its owning batch. Fields include: `status`, `pid`, `completed`, `expected`, `elapsed_seconds`, `updated_utc`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
