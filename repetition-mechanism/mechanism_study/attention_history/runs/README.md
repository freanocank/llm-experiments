# runs — Raw runs organized by model or batch

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Raw runs organized by model or batch.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [calibrations.jsonl](calibrations.jsonl) — Per-case calibration and original-path consistency checks. Fields include: `record_id`, `mode`, `onset`, `loop_start`, `period`, `max_abs_logit_error`.

- `qwen7b_instruct_plain__craft__shots0__attention.pt` — Tensor/internal-state attachment kept locally; shape is not inferred from the filename.

- `qwen7b_instruct_plain__craft__shots1__attention.pt` — Tensor/internal-state attachment kept locally; shape is not inferred from the filename.

- `qwen7b_instruct_plain__craft__shots8__attention.pt` — Tensor/internal-state attachment kept locally; shape is not inferred from the filename.

- `qwen7b_instruct_plain__support__shots0__attention.pt` — Tensor/internal-state attachment kept locally; shape is not inferred from the filename.

- [run_manifest.json](run_manifest.json) — Identity/provenance manifest for the run, sources or delivery. Fields include: `created_utc`, `model_path`, `identity`, `parent_delivery_sha256`, `required_parent_sources_sha256`, `parent_layout_note`.

- [status.json](status.json) — Progress/status snapshot for its owning batch. Fields include: `status`, `completed_utc`, `elapsed_seconds`, `output_sha256`.

- [trials.jsonl](trials.jsonl) — Raw results for individual control/intervention trials. Fields include: `trial_id`, `record_id`, `term`, `shots`, `group`, `mode`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

These files retain data or process records from their own runs. Check filenames together with model, condition and batch identity. Preserve raw inputs/outputs and create a separate directory for a new run.

[Return to the parent guide](../README.md)
