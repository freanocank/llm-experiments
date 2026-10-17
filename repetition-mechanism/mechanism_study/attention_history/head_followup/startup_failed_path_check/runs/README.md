# runs — Raw runs organized by model or batch

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Raw runs organized by model or batch.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [run_manifest.json](run_manifest.json) — Identity/provenance manifest for the run, sources or delivery. Fields include: `created_utc`, `k`, `seeds`, `probe_seeds`, `parent_manifest_sha256`, `inputs_sha256`.

- [status.json](status.json) — Progress/status snapshot for its owning batch. Fields include: `status`, `updated_utc`, `error`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

These files retain data or process records from their own runs. Check filenames together with model, condition and batch identity. Preserve raw inputs/outputs and create a separate directory for a new run.

[Return to the parent guide](../README.md)
