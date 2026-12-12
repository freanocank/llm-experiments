# Find the original score before an intervention

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

For the corrected layer curves, open completion-7b-lens-v1 or completion-14b-lens-v1. Match the term and condition to the [input file](../../data/processed/dataset.jsonl). A row in one of these files measures one prompt at several layers. Additional layers do not add independent terms.

The exp219 rows with the old examples were [excluded](../void/VOID.md). The files ending in backup, badcond7.bak or smoke preserve an earlier version or a technical check. The [rerun report](../completion/FINAL_REPORT.md) identifies the measurements used after repair.

### Corrected layer readouts

[completion-14b-lens-v1.jsonl](completion-14b-lens-v1.jsonl) · [completion-14b-lens-v1.run.json](completion-14b-lens-v1.run.json) · [completion-7b-lens-v1.jsonl](completion-7b-lens-v1.jsonl) · [completion-7b-lens-v1.run.json](completion-7b-lens-v1.run.json)

### Supplementary Instruct fields

[completion-05bi-fields-v1.jsonl](completion-05bi-fields-v1.jsonl) · [completion-05bi-fields-v1.run.json](completion-05bi-fields-v1.run.json) · [completion-14bi-fields-v1.jsonl](completion-14bi-fields-v1.jsonl) · [completion-14bi-fields-v1.run.json](completion-14bi-fields-v1.run.json) · [completion-15bi-fields-v1.jsonl](completion-15bi-fields-v1.jsonl) · [completion-15bi-fields-v1.run.json](completion-15bi-fields-v1.run.json) · [completion-7bi-fields-v1.jsonl](completion-7bi-fields-v1.jsonl) · [completion-7bi-fields-v1.run.json](completion-7bi-fields-v1.run.json)

### Replaced versions

[exp166-7b_166words_backup.jsonl](exp166-7b_166words_backup.jsonl) · [exp166-7b_166words_backup_meta.json](exp166-7b_166words_backup_meta.json) · [exp224-14b-instruct.jsonl.badcond7.bak](exp224-14b-instruct.jsonl.badcond7.bak)

### 224-term series

[exp224-05b-instruct.jsonl](exp224-05b-instruct.jsonl) · [exp224-05b.jsonl](exp224-05b.jsonl) · [exp224-05b_meta.json](exp224-05b_meta.json) · [exp224-14b-cond7.jsonl](exp224-14b-cond7.jsonl) · [exp224-14b-instruct.jsonl](exp224-14b-instruct.jsonl) · [exp224-14b.jsonl](exp224-14b.jsonl) · [exp224-15b-instruct-cond7.jsonl](exp224-15b-instruct-cond7.jsonl) · [exp224-15b-instruct.jsonl](exp224-15b-instruct.jsonl) · [exp224-7b-cond7.jsonl](exp224-7b-cond7.jsonl) · [exp224-7b-instruct-cond7.jsonl](exp224-7b-instruct-cond7.jsonl) · [exp224-7b-instruct.jsonl](exp224-7b-instruct.jsonl) · [exp224-7b.jsonl](exp224-7b.jsonl) · [exp224-7b_meta.json](exp224-7b_meta.json) · [exp224-cond7.jsonl](exp224-cond7.jsonl) · [exp224-cond7_meta.json](exp224-cond7_meta.json) · [exp224.jsonl](exp224.jsonl) · [exp224_meta.json](exp224_meta.json)

### Earlier inputs and versions

[exp166-7b.jsonl](exp166-7b.jsonl) · [exp166-7b_meta.json](exp166-7b_meta.json) · [exp166.jsonl](exp166.jsonl) · [exp166_gain.jsonl](exp166_gain.jsonl) · [exp166_meta.json](exp166_meta.json) · [exp166_neutral.json](exp166_neutral.json) · [exp219-05b_meta.json](exp219-05b_meta.json) · [exp219-7b_meta.json](exp219-7b_meta.json) · [exp219_meta.json](exp219_meta.json) · [exp95-7b.jsonl](exp95-7b.jsonl) · [exp95-7b_meta.json](exp95-7b_meta.json) · [exp95.jsonl](exp95.jsonl) · [exp95_gain.jsonl](exp95_gain.jsonl) · [exp95_meta.json](exp95_meta.json) · [exp95_neutral.json](exp95_neutral.json) · [qwen2.5-1.5b-v3.jsonl](qwen2.5-1.5b-v3.jsonl) · [qwen2.5-1.5b-v3_gain.jsonl](qwen2.5-1.5b-v3_gain.jsonl) · [qwen2.5-1.5b-v3_meta.json](qwen2.5-1.5b-v3_meta.json) · [qwen2.5-1.5b-v3_neutral.json](qwen2.5-1.5b-v3_neutral.json) · [qwen2.5-1.5b-v3_onsetsummary.json](qwen2.5-1.5b-v3_onsetsummary.json) · [qwen2.5-1.5b-v3_per_term.csv](qwen2.5-1.5b-v3_per_term.csv) · [qwen2.5-1.5b-v3_summary.json](qwen2.5-1.5b-v3_summary.json) · [qwen2.5-1.5b-v4.jsonl](qwen2.5-1.5b-v4.jsonl) · [qwen2.5-1.5b-v4_gain.jsonl](qwen2.5-1.5b-v4_gain.jsonl) · [qwen2.5-1.5b-v4_meta.json](qwen2.5-1.5b-v4_meta.json) · [qwen2.5-1.5b-v4_neutral.json](qwen2.5-1.5b-v4_neutral.json) · [qwen2.5-1.5b-v4_onsetsummary.json](qwen2.5-1.5b-v4_onsetsummary.json) · [qwen2.5-7b.jsonl](qwen2.5-7b.jsonl) · [qwen2.5-7b_meta.json](qwen2.5-7b_meta.json)

### Checks of the repair

[dsh001_smoke_15bi.jsonl](dsh001_smoke_15bi.jsonl) · [dsh001_smoke_15bi.run.json](dsh001_smoke_15bi.run.json) · [dsh001_smoke_15bi_big.jsonl](dsh001_smoke_15bi_big.jsonl) · [dsh001_smoke_15bi_big.run.json](dsh001_smoke_15bi_big.run.json) · [dsh001_smoke_big.jsonl](dsh001_smoke_big.jsonl) · [dsh001_smoke_big.run.json](dsh001_smoke_big.run.json) · [dsh001_smoke_hf.jsonl](dsh001_smoke_hf.jsonl) · [dsh001_smoke_hf.run.json](dsh001_smoke_hf.run.json) · [dsh001_smoke_hf_meta.json](dsh001_smoke_hf_meta.json) · [dsh002_smoke_15bi.jsonl](dsh002_smoke_15bi.jsonl) · [dsh002_smoke_15bi.run.json](dsh002_smoke_15bi.run.json) · [dsh002_smoke_15bi_big.jsonl](dsh002_smoke_15bi_big.jsonl) · [dsh002_smoke_15bi_big.run.json](dsh002_smoke_15bi_big.run.json) · [dsh002_smoke_big.jsonl](dsh002_smoke_big.jsonl) · [dsh002_smoke_big.run.json](dsh002_smoke_big.run.json) · [dsh002_smoke_hf.jsonl](dsh002_smoke_hf.jsonl) · [dsh002_smoke_hf_meta.json](dsh002_smoke_hf_meta.json) · [dsh002b_smoke_hf.jsonl](dsh002b_smoke_hf.jsonl) · [dsh002b_smoke_hf.run.json](dsh002b_smoke_hf.run.json) · [dsh002b_smoke_hf_meta.json](dsh002b_smoke_hf_meta.json)
