# 查替换内部状态之前的原始分数

[English](README.md) | 中文 · [返回上一级](../README_ZH.md)

<!-- directory-readme: v1 -->

核对修订后的逐层曲线，先找 completion-7b-lens-v1 或 completion-14b-lens-v1。按术语和条件在[输入表](../../data/processed/dataset.jsonl)里找到同一条提示。每一行记录同一条提示在多层的读数，层数再多也只对应同一个输入。

旧示例产生的一批 exp219 回答已[作废](../void/VOID.md)。带 backup、badcond7.bak 或 smoke 的文件用来追溯旧版和试跑。要确认哪批读数用于修订后的分析，查[补测报告](../completion/FINAL_REPORT.md)。

### 修订后的逐层读数

[completion-14b-lens-v1.jsonl](completion-14b-lens-v1.jsonl) · [completion-14b-lens-v1.run.json](completion-14b-lens-v1.run.json) · [completion-7b-lens-v1.jsonl](completion-7b-lens-v1.jsonl) · [completion-7b-lens-v1.run.json](completion-7b-lens-v1.run.json)

### 补录的指令模型字段

[completion-05bi-fields-v1.jsonl](completion-05bi-fields-v1.jsonl) · [completion-05bi-fields-v1.run.json](completion-05bi-fields-v1.run.json) · [completion-14bi-fields-v1.jsonl](completion-14bi-fields-v1.jsonl) · [completion-14bi-fields-v1.run.json](completion-14bi-fields-v1.run.json) · [completion-15bi-fields-v1.jsonl](completion-15bi-fields-v1.jsonl) · [completion-15bi-fields-v1.run.json](completion-15bi-fields-v1.run.json) · [completion-7bi-fields-v1.jsonl](completion-7bi-fields-v1.jsonl) · [completion-7bi-fields-v1.run.json](completion-7bi-fields-v1.run.json)

### 被替换的旧版本

[exp166-7b_166words_backup.jsonl](exp166-7b_166words_backup.jsonl) · [exp166-7b_166words_backup_meta.json](exp166-7b_166words_backup_meta.json) · [exp224-14b-instruct.jsonl.badcond7.bak](exp224-14b-instruct.jsonl.badcond7.bak)

### 224 词系列的不同模型与条件

[exp224-05b-instruct.jsonl](exp224-05b-instruct.jsonl) · [exp224-05b.jsonl](exp224-05b.jsonl) · [exp224-05b_meta.json](exp224-05b_meta.json) · [exp224-14b-cond7.jsonl](exp224-14b-cond7.jsonl) · [exp224-14b-instruct.jsonl](exp224-14b-instruct.jsonl) · [exp224-14b.jsonl](exp224-14b.jsonl) · [exp224-15b-instruct-cond7.jsonl](exp224-15b-instruct-cond7.jsonl) · [exp224-15b-instruct.jsonl](exp224-15b-instruct.jsonl) · [exp224-7b-cond7.jsonl](exp224-7b-cond7.jsonl) · [exp224-7b-instruct-cond7.jsonl](exp224-7b-instruct-cond7.jsonl) · [exp224-7b-instruct.jsonl](exp224-7b-instruct.jsonl) · [exp224-7b.jsonl](exp224-7b.jsonl) · [exp224-7b_meta.json](exp224-7b_meta.json) · [exp224-cond7.jsonl](exp224-cond7.jsonl) · [exp224-cond7_meta.json](exp224-cond7_meta.json) · [exp224.jsonl](exp224.jsonl) · [exp224_meta.json](exp224_meta.json)

### 更早几批输入及版本

[exp166-7b.jsonl](exp166-7b.jsonl) · [exp166-7b_meta.json](exp166-7b_meta.json) · [exp166.jsonl](exp166.jsonl) · [exp166_gain.jsonl](exp166_gain.jsonl) · [exp166_meta.json](exp166_meta.json) · [exp166_neutral.json](exp166_neutral.json) · [exp219-05b_meta.json](exp219-05b_meta.json) · [exp219-7b_meta.json](exp219-7b_meta.json) · [exp219_meta.json](exp219_meta.json) · [exp95-7b.jsonl](exp95-7b.jsonl) · [exp95-7b_meta.json](exp95-7b_meta.json) · [exp95.jsonl](exp95.jsonl) · [exp95_gain.jsonl](exp95_gain.jsonl) · [exp95_meta.json](exp95_meta.json) · [exp95_neutral.json](exp95_neutral.json) · [qwen2.5-1.5b-v3.jsonl](qwen2.5-1.5b-v3.jsonl) · [qwen2.5-1.5b-v3_gain.jsonl](qwen2.5-1.5b-v3_gain.jsonl) · [qwen2.5-1.5b-v3_meta.json](qwen2.5-1.5b-v3_meta.json) · [qwen2.5-1.5b-v3_neutral.json](qwen2.5-1.5b-v3_neutral.json) · [qwen2.5-1.5b-v3_onsetsummary.json](qwen2.5-1.5b-v3_onsetsummary.json) · [qwen2.5-1.5b-v3_per_term.csv](qwen2.5-1.5b-v3_per_term.csv) · [qwen2.5-1.5b-v3_summary.json](qwen2.5-1.5b-v3_summary.json) · [qwen2.5-1.5b-v4.jsonl](qwen2.5-1.5b-v4.jsonl) · [qwen2.5-1.5b-v4_gain.jsonl](qwen2.5-1.5b-v4_gain.jsonl) · [qwen2.5-1.5b-v4_meta.json](qwen2.5-1.5b-v4_meta.json) · [qwen2.5-1.5b-v4_neutral.json](qwen2.5-1.5b-v4_neutral.json) · [qwen2.5-1.5b-v4_onsetsummary.json](qwen2.5-1.5b-v4_onsetsummary.json) · [qwen2.5-7b.jsonl](qwen2.5-7b.jsonl) · [qwen2.5-7b_meta.json](qwen2.5-7b_meta.json)

### 修订过程中的小规模检查

[dsh001_smoke_15bi.jsonl](dsh001_smoke_15bi.jsonl) · [dsh001_smoke_15bi.run.json](dsh001_smoke_15bi.run.json) · [dsh001_smoke_15bi_big.jsonl](dsh001_smoke_15bi_big.jsonl) · [dsh001_smoke_15bi_big.run.json](dsh001_smoke_15bi_big.run.json) · [dsh001_smoke_big.jsonl](dsh001_smoke_big.jsonl) · [dsh001_smoke_big.run.json](dsh001_smoke_big.run.json) · [dsh001_smoke_hf.jsonl](dsh001_smoke_hf.jsonl) · [dsh001_smoke_hf.run.json](dsh001_smoke_hf.run.json) · [dsh001_smoke_hf_meta.json](dsh001_smoke_hf_meta.json) · [dsh002_smoke_15bi.jsonl](dsh002_smoke_15bi.jsonl) · [dsh002_smoke_15bi.run.json](dsh002_smoke_15bi.run.json) · [dsh002_smoke_15bi_big.jsonl](dsh002_smoke_15bi_big.jsonl) · [dsh002_smoke_15bi_big.run.json](dsh002_smoke_15bi_big.run.json) · [dsh002_smoke_big.jsonl](dsh002_smoke_big.jsonl) · [dsh002_smoke_big.run.json](dsh002_smoke_big.run.json) · [dsh002_smoke_hf.jsonl](dsh002_smoke_hf.jsonl) · [dsh002_smoke_hf_meta.json](dsh002_smoke_hf_meta.json) · [dsh002b_smoke_hf.jsonl](dsh002b_smoke_hf.jsonl) · [dsh002b_smoke_hf.run.json](dsh002b_smoke_hf.run.json) · [dsh002b_smoke_hf_meta.json](dsh002b_smoke_hf_meta.json)
