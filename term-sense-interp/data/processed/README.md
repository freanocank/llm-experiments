# processed — Constructed experiment inputs and dataset summary

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Constructed experiment inputs and dataset summary.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- [versions/](versions/README.md) — Sub-batch or supporting material for the owning experiment; see its local file descriptions.

## Files in this directory

- [dataset.jsonl](dataset.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `condition`, `sentence`, `prompt`, `cand_everyday`, `cand_gaming`.

- [dataset_summary.json](dataset_summary.json) — Summary derived from existing records. Fields include: `units`, `content_hash`, `versions_kept`, `terms`, `fewshot`, `by_condition`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

These files retain data or process records from their own runs. Check filenames together with model, condition and batch identity. Preserve raw inputs/outputs and create a separate directory for a new run.

[Return to the parent guide](../README.md)
