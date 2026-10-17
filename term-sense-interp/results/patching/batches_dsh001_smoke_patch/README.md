# batches_dsh001_smoke_patch — Original shards for this run; file indices support resumption and provenance

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Original shards for this run; file indices support resumption and provenance.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [batch_000.jsonl](batch_000.jsonl) — A shard of raw results; reconcile with sibling shards for the batch. Fields include: `term`, `layer`, `mode`, `design_version`, `source_pos`, `donor_pos`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

These files retain data or process records from their own runs. Check filenames together with model, condition and batch identity. Preserve raw inputs/outputs and create a separate directory for a new run.

[Return to the parent guide](../README.md)
