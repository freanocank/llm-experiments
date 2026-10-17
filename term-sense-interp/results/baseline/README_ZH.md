# baseline — 逐层读数及候选分数的历史基线

[English](README.md) | 中文

<!-- directory-readme: v1 -->

逐层读数及候选分数的历史基线。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [completion-05bi-fields-v1.jsonl](completion-05bi-fields-v1.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `completion-05bi-fields-v1.lock` — 运行互斥锁；不是实验结果。

- [completion-05bi-fields-v1.run.json](completion-05bi-fields-v1.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [completion-14b-lens-v1.jsonl](completion-14b-lens-v1.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `completion-14b-lens-v1.lock` — 运行互斥锁；不是实验结果。

- [completion-14b-lens-v1.run.json](completion-14b-lens-v1.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [completion-14bi-fields-v1.jsonl](completion-14bi-fields-v1.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `completion-14bi-fields-v1.lock` — 运行互斥锁；不是实验结果。

- [completion-14bi-fields-v1.run.json](completion-14bi-fields-v1.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [completion-15bi-fields-v1.jsonl](completion-15bi-fields-v1.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `completion-15bi-fields-v1.lock` — 运行互斥锁；不是实验结果。

- [completion-15bi-fields-v1.run.json](completion-15bi-fields-v1.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [completion-7b-lens-v1.jsonl](completion-7b-lens-v1.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `completion-7b-lens-v1.lock` — 运行互斥锁；不是实验结果。

- [completion-7b-lens-v1.run.json](completion-7b-lens-v1.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [completion-7bi-fields-v1.jsonl](completion-7bi-fields-v1.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `completion-7bi-fields-v1.lock` — 运行互斥锁；不是实验结果。

- [completion-7bi-fields-v1.run.json](completion-7bi-fields-v1.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [dsh001_smoke_15bi.jsonl](dsh001_smoke_15bi.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `dsh001_smoke_15bi.lock` — 运行互斥锁；不是实验结果。

- [dsh001_smoke_15bi.run.json](dsh001_smoke_15bi.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [dsh001_smoke_15bi_big.jsonl](dsh001_smoke_15bi_big.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `dsh001_smoke_15bi_big.lock` — 运行互斥锁；不是实验结果。

- [dsh001_smoke_15bi_big.run.json](dsh001_smoke_15bi_big.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [dsh001_smoke_big.jsonl](dsh001_smoke_big.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `dsh001_smoke_big.lock` — 运行互斥锁；不是实验结果。

- [dsh001_smoke_big.run.json](dsh001_smoke_big.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [dsh001_smoke_hf.jsonl](dsh001_smoke_hf.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `dsh001_smoke_hf.lock` — 运行互斥锁；不是实验结果。

- [dsh001_smoke_hf.run.json](dsh001_smoke_hf.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [dsh001_smoke_hf_meta.json](dsh001_smoke_hf_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `loader`。

- [dsh002_smoke_15bi.jsonl](dsh002_smoke_15bi.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `dsh002_smoke_15bi.lock` — 运行互斥锁；不是实验结果。

- [dsh002_smoke_15bi.run.json](dsh002_smoke_15bi.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [dsh002_smoke_15bi_big.jsonl](dsh002_smoke_15bi_big.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `dsh002_smoke_15bi_big.lock` — 运行互斥锁；不是实验结果。

- [dsh002_smoke_15bi_big.run.json](dsh002_smoke_15bi_big.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [dsh002_smoke_big.jsonl](dsh002_smoke_big.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `dsh002_smoke_big.lock` — 运行互斥锁；不是实验结果。

- [dsh002_smoke_big.run.json](dsh002_smoke_big.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [dsh002_smoke_hf.jsonl](dsh002_smoke_hf.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `dsh002_smoke_hf.lock` — 运行互斥锁；不是实验结果。

- [dsh002_smoke_hf_meta.json](dsh002_smoke_hf_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `loader`。

- [dsh002b_smoke_hf.jsonl](dsh002b_smoke_hf.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- `dsh002b_smoke_hf.lock` — 运行互斥锁；不是实验结果。

- [dsh002b_smoke_hf.run.json](dsh002b_smoke_hf.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [dsh002b_smoke_hf_meta.json](dsh002b_smoke_hf_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `loader`。

- [exp166-7b.jsonl](exp166-7b.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp166-7b_166words_backup.jsonl](exp166-7b_166words_backup.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp166-7b_166words_backup_meta.json](exp166-7b_166words_backup_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `loader`。

- [exp166-7b_meta.json](exp166-7b_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `loader`。

- [exp166.jsonl](exp166.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp166_gain.jsonl](exp166_gain.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp166_meta.json](exp166_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `lens_selfcheck_max_abs_diff`。

- [exp166_neutral.json](exp166_neutral.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`snowball`, `feed`, `farm`, `carry`, `tank`, `support`。

- [exp219-05b_meta.json](exp219-05b_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `loader`。

- [exp219-7b_meta.json](exp219-7b_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `loader`。

- [exp219_meta.json](exp219_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `lens_selfcheck_max_abs_diff`。

- [exp224-05b-instruct.jsonl](exp224-05b-instruct.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp224-05b.jsonl](exp224-05b.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp224-05b_meta.json](exp224-05b_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `loader`。

- [exp224-14b-cond7.jsonl](exp224-14b-cond7.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp224-14b-instruct.jsonl](exp224-14b-instruct.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp224-14b-instruct.jsonl.badcond7.bak](exp224-14b-instruct.jsonl.badcond7.bak) — 辅助文件；具体语义见所属批次说明。

- [exp224-14b.jsonl](exp224-14b.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp224-15b-instruct-cond7.jsonl](exp224-15b-instruct-cond7.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp224-15b-instruct.jsonl](exp224-15b-instruct.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp224-7b-cond7.jsonl](exp224-7b-cond7.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp224-7b-instruct-cond7.jsonl](exp224-7b-instruct-cond7.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp224-7b-instruct.jsonl](exp224-7b-instruct.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp224-7b.jsonl](exp224-7b.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp224-7b_meta.json](exp224-7b_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `loader`。

- [exp224-cond7.jsonl](exp224-cond7.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp224-cond7_meta.json](exp224-cond7_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `lens_selfcheck_max_abs_diff`。

- [exp224.jsonl](exp224.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp224_meta.json](exp224_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `lens_selfcheck_max_abs_diff`。

- [exp95-7b.jsonl](exp95-7b.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp95-7b_meta.json](exp95-7b_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `loader`。

- [exp95.jsonl](exp95.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp95_gain.jsonl](exp95_gain.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [exp95_meta.json](exp95_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `lens_selfcheck_max_abs_diff`。

- [exp95_neutral.json](exp95_neutral.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`snowball`, `feed`, `farm`, `carry`, `tank`, `support`。

- [qwen2.5-1.5b-v3.jsonl](qwen2.5-1.5b-v3.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [qwen2.5-1.5b-v3_gain.jsonl](qwen2.5-1.5b-v3_gain.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [qwen2.5-1.5b-v3_meta.json](qwen2.5-1.5b-v3_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `lens_selfcheck_max_abs_diff`。

- [qwen2.5-1.5b-v3_neutral.json](qwen2.5-1.5b-v3_neutral.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`snowball`, `feed`, `farm`, `carry`, `tank`, `support`。

- [qwen2.5-1.5b-v3_onsetsummary.json](qwen2.5-1.5b-v3_onsetsummary.json) — 从已有记录整理的汇总。字段包括：`tag`, `metric`, `excluded_terms`, `by_condition`, `contrasts`, `per_term`。

- [qwen2.5-1.5b-v3_per_term.csv](qwen2.5-1.5b-v3_per_term.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`term`, `shift_type`, `noctx`, `everyday`, `gaming`, `glossary`。

- [qwen2.5-1.5b-v3_summary.json](qwen2.5-1.5b-v3_summary.json) — 从已有记录整理的汇总。字段包括：`tag`, `metric`, `n_terms`, `by_condition`, `patterns`, `by_shift_type`。

- [qwen2.5-1.5b-v4.jsonl](qwen2.5-1.5b-v4.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [qwen2.5-1.5b-v4_gain.jsonl](qwen2.5-1.5b-v4_gain.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [qwen2.5-1.5b-v4_meta.json](qwen2.5-1.5b-v4_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `lens_selfcheck_max_abs_diff`。

- [qwen2.5-1.5b-v4_neutral.json](qwen2.5-1.5b-v4_neutral.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`snowball`, `feed`, `farm`, `carry`, `tank`, `support`。

- [qwen2.5-1.5b-v4_onsetsummary.json](qwen2.5-1.5b-v4_onsetsummary.json) — 从已有记录整理的汇总。字段包括：`tag`, `metric`, `excluded_terms`, `by_condition`, `contrasts`, `per_term`。

- [qwen2.5-7b.jsonl](qwen2.5-7b.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [qwen2.5-7b_meta.json](qwen2.5-7b_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `loader`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

这些文件保留所属运行的数据或过程。文件名、模型、条件和批次需要一起核对；原始输入输出保持不变，新的运行另建目录。

[返回上一级说明](../README_ZH.md)
