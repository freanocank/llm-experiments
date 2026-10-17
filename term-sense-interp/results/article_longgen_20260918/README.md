# article_longgen_20260918 — Earlier article cases with longer generation windows

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Earlier article cases with longer generation windows.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- [code/](code/README.md) — Execution and analysis code for this batch.

- [frozen/](frozen) — Frozen inputs, plans or execution code.

## Files in this directory

- [observations.jsonl](observations.jsonl) — Per-case observations; actual fields and measurements depend on the owning batch. Fields include: `record_id`, `term`, `condition`, `sentence`, `prompt`, `prompt_token_ids`.

- [plan.json](plan.json) — Run configuration, conditions and input sources. Fields include: `purpose`, `max_new_tokens`, `decoding`, `dtype`, `device`, `variants`.

- [run.log](run.log) — Terminal output containing progress or failure evidence.

- [status.json](status.json) — Progress/status snapshot for its owning batch. Fields include: `status`, `pid`, `completed`, `expected`, `max_new_tokens`, `torch`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
