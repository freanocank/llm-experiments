# qwen7b_instruct_plain — Sub-batch or supporting material for the owning experiment; see its local file descriptions

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Sub-batch or supporting material for the owning experiment; see its local file descriptions.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- `vectors/` — Local tensor attachments omitted from normal Git clones.

## Files in this directory

- [observations.checks.json](observations.checks.json) — Saved program-check results. Fields include: `self_margin_delta`, `self_generated_equal`, `reference_margin_delta`, `reference_top1_equal`, `technical_only`, `teacher_forced_first_logit_errors`.

- [observations.jsonl](observations.jsonl) — Per-case observations; actual fields and measurements depend on the owning batch. Fields include: `record_id`, `term`, `condition`, `sentence`, `prompt`, `prompt_token_ids`.

- [observations.launch.json](observations.launch.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `args`, `pid`, `started_utc`.

- `observations.lock` — Runtime lock, not an experiment result.

- [observations.log](observations.log) — Terminal output containing progress or failure evidence.

- [observations.run.json](observations.run.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`.

- [observations.status.json](observations.status.json) — Progress/status snapshot for its owning batch. Fields include: `status`, `pid`, `completed`, `expected`, `elapsed_seconds`, `updated_utc`.

- [patches.checks.json](patches.checks.json) — Saved program-check results. Fields include: `self_margin_delta`, `self_generated_equal`, `reference_margin_delta`, `reference_top1_equal`, `technical_only`.

- [patches.jsonl](patches.jsonl) — Per-case patching/intervention results. Fields include: `record_id`, `term`, `condition`, `sentence`, `prompt`, `prompt_token_ids`.

- [patches.launch.json](patches.launch.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `args`, `pid`, `started_utc`.

- `patches.lock` — Runtime lock, not an experiment result.

- [patches.log](patches.log) — Terminal output containing progress or failure evidence.

- [patches.run.json](patches.run.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`.

- [patches.status.json](patches.status.json) — Progress/status snapshot for its owning batch. Fields include: `status`, `pid`, `completed`, `expected`, `elapsed_seconds`, `updated_utc`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
