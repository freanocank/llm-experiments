# patching — Activation-patching results and shards

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Activation-patching results and shards.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- [batches_completion-15b-patch-v2/](batches_completion-15b-patch-v2/README.md) — Original shards for this run; file indices support resumption and provenance.

- [batches_completion-7b-patch-v2/](batches_completion-7b-patch-v2/README.md) — Original shards for this run; file indices support resumption and provenance.

- [batches_dsh001_smoke_patch/](batches_dsh001_smoke_patch/README.md) — Original shards for this run; file indices support resumption and provenance.

- [batches_exp166/](batches_exp166/README.md) — Original shards for this run; file indices support resumption and provenance.

- [batches_exp166-7b/](batches_exp166-7b/README.md) — Original shards for this run; file indices support resumption and provenance.

- [batches_exp219/](batches_exp219/README.md) — Original shards for this run; file indices support resumption and provenance.

- [batches_exp219-7b/](batches_exp219-7b/README.md) — Original shards for this run; file indices support resumption and provenance.

- [batches_exp224/](batches_exp224/README.md) — Original shards for this run; file indices support resumption and provenance.

- [batches_exp224-7b/](batches_exp224-7b/README.md) — Original shards for this run; file indices support resumption and provenance.

- [batches_qwen2.5-1.5b/](batches_qwen2.5-1.5b/README.md) — Original shards for this run; file indices support resumption and provenance.

- [batches_qwen2.5-7b/](batches_qwen2.5-7b/README.md) — Original shards for this run; file indices support resumption and provenance.

## Files in this directory

- [completion-15b-patch-v2.jsonl](completion-15b-patch-v2.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `layer`, `mode`, `design_version`, `source_pos`, `donor_pos`.

- `completion-15b-patch-v2.lock` — Runtime lock, not an experiment result.

- [completion-15b-patch-v2.run.json](completion-15b-patch-v2.run.json) — Structured configuration/support record; field meanings are not guessed from the name.

- [completion-7b-patch-v2.jsonl](completion-7b-patch-v2.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `layer`, `mode`, `design_version`, `source_pos`, `donor_pos`.

- `completion-7b-patch-v2.lock` — Runtime lock, not an experiment result.

- [completion-7b-patch-v2.run.json](completion-7b-patch-v2.run.json) — Structured configuration/support record; field meanings are not guessed from the name.

- [dsh001_smoke_patch.jsonl](dsh001_smoke_patch.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `layer`, `mode`, `design_version`, `source_pos`, `donor_pos`.

- `dsh001_smoke_patch.lock` — Runtime lock, not an experiment result.

- [dsh001_smoke_patch.run.json](dsh001_smoke_patch.run.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`.

- [exp166-7b.jsonl](exp166-7b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `layer`, `mode`, `margin`, `base_margin`, `shift`.

- [exp166.jsonl](exp166.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `layer`, `mode`, `margin`, `base_margin`, `shift`.

- [exp219-7b.jsonl](exp219-7b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `layer`, `mode`, `margin`, `base_margin`, `shift`.

- [exp219.jsonl](exp219.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `layer`, `mode`, `margin`, `base_margin`, `shift`.

- [exp224-7b.jsonl](exp224-7b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `layer`, `mode`, `margin`, `base_margin`, `shift`.

- [exp224.jsonl](exp224.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `layer`, `mode`, `margin`, `base_margin`, `shift`.

- [qwen2.5-1.5b.jsonl](qwen2.5-1.5b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `layer`, `mode`, `margin`, `base_margin`, `shift`.

- [qwen2.5-7b.jsonl](qwen2.5-7b.jsonl) — Line-delimited records; interpret using the owning batch documentation. Fields include: `term`, `layer`, `mode`, `margin`, `base_margin`, `shift`.

- [summary.json](summary.json) — Summary derived from existing records. Fields include: `exp224`, `exp224-7b`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

These files retain data or process records from their own runs. Check filenames together with model, condition and batch identity. Preserve raw inputs/outputs and create a separate directory for a new run.

[Return to the parent guide](../README.md)
