# experiment — Original ablation run, frozen inputs and validation

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Original ablation run, frozen inputs and validation.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- [frozen/](frozen) — Frozen inputs, plans or execution code.

## Files in this directory

- [HANDOFF_TO_MECHANISM.md](HANDOFF_TO_MECHANISM.md) — Handoff notes and task boundaries.

- [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json) — Record that inference resources were released. Fields include: `released`, `status`, `completed`, `released_utc`.

- [analyze.py](analyze.py) — Recompute metrics and checks for its owning batch.

- [metrics.json](metrics.json) — Behavior metrics by example count, repetition criterion and source hashes. Fields include: `metrics`, `by_shots`, `loop_rule`, `source_sha256`, `analysis_sha256`.

- [observations.jsonl](observations.jsonl) — Per-case observations; actual fields and measurements depend on the owning batch. Fields include: `record_id`, `original_record_id`, `variant`, `family`, `prompt_style`, `term`.

- [plan.json](plan.json) — Run configuration, conditions and input sources. Fields include: `created_utc`, `expected`, `research_question`, `counts`, `terms`, `models`.

- [prepare.py](prepare.py) — Prepare/freeze run inputs and plan; do not overwrite historical batches.

- [results_table.md](results_table.md) — Saved per-condition results table.

- [run.log](run.log) — Terminal output containing progress or failure evidence.

- [run.py](run.py) — Execute the model experiment for its owning batch.

- [status.json](status.json) — Progress/status snapshot for its owning batch. Fields include: `pid`, `expected`, `completed`, `started_utc`, `plan_sha256`, `torch`.

- [validation.json](validation.json) — Saved validation checks/results, not a newly executed validation. Fields include: `status`, `records`, `unique_inputs`, `original_8shot_full_token_matches`, `matched_model_input_pairs`, `all_token_text_roundtrips`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

This is the original 0/1/8-example run. Read the conditions and settings in `plan.json`, then consult `observations.jsonl`, `status.json` and `validation.json`. `prepare.py` and `run.py` may write data or load models; reading the records does not require executing them.

[Return to the parent guide](../README.md)
