# runs — Raw runs organized by model or batch

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Raw runs organized by model or batch.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [probe_inputs.json](probe_inputs.json) — Token pool and synthetic probe inputs for independent head selection. Fields include: `pool_token_ids`, `probes`.

- `probe_scores.pt` — Tensor/internal-state attachment kept locally; shape is not inferred from the filename.

- [run_manifest.json](run_manifest.json) — Identity/provenance manifest for the run, sources or delivery. Fields include: `created_utc`, `k`, `seeds`, `probe_seeds`, `parent_manifest_sha256`, `inputs_sha256`.

- [selection_k24.json](selection_k24.json) — Candidate heads, scores and random control sets for the specified selection size. Fields include: `k`, `candidates`, `heads`, `random_sets`.

- [selection_k8.json](selection_k8.json) — Candidate heads, scores and random control sets for the specified selection size. Fields include: `k`, `candidates`, `heads`, `random_sets`.

- [status.json](status.json) — Progress/status snapshot for its owning batch. Fields include: `status`, `completed_utc`, `elapsed_seconds`, `output_sha256`.

- [trials.jsonl](trials.jsonl) — Raw results for individual control/intervention trials. Fields include: `trial_id`, `record_id`, `k`, `arm`, `mode`, `seed`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

These files retain data or process records from their own runs. Check filenames together with model, condition and batch identity. Preserve raw inputs/outputs and create a separate directory for a new run.

[Return to the parent guide](../README.md)
