# evidence — 已封存文件的完整性清单

[English](README.md) | 中文

<!-- directory-readme: v1 -->

已封存文件的完整性清单。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [candidate_boundary_preflight.json](candidate_boundary_preflight.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`dataset_sha256`, `n_continuations`, `empty`, `min_tokens`, `max_tokens`, `errors`。

- [candidate_score_equivalence.json](candidate_score_equivalence.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`passed`, `max_abs_error`, `fields`, `rows`, `reference`, `candidate`。

- [final_acceptance.json](final_acceptance.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`accepted_at`, `planned_jobs`, `complete_jobs`, `failed_jobs`, `missing_jobs`, `planned_result_units`。

- [final_source_index.json](final_source_index.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。

- [freegen_coverage.json](freegen_coverage.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`old_keys`, `new_keys`, `intersection`, `union`, `expected`, `complete`。

- [frozen_input_hash_check.json](frozen_input_hash_check.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`source_dataset`, `old_result`, `frozen_file`。

- [heartbeat_latest.json](heartbeat_latest.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`checked_at`, `state`, `complete_jobs`, `verified_jobs`, `failed_jobs`, `missing_jobs`。

- [historical_hash_check.json](historical_hash_check.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`checked_at`, `changed`, `n_files`。

- [historical_hashes.json](historical_hashes.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`data/processed/dataset.jsonl`, `results/baseline/exp224-05b.jsonl`, `results/baseline/exp224-14b-cond7.jsonl`, `results/baseline/exp224-7b-cond7.jsonl`, `results/baseline/exp224-7b-instruct-cond7.jsonl`, `results/baseline/exp224-7b.jsonl`。

- [independent_verification.json](independent_verification.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`checked_at`, `jobs`, `verified`, `planned`, `failed_verification`。

- [score-05b-v1-selected-logits.json](score-05b-v1-selected-logits.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`max_error`, `dtype`。

- [score-14b-v1-selected-logits.json](score-14b-v1-selected-logits.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`max_error`, `dtype`。

- [score-15b-v1-selected-logits.json](score-15b-v1-selected-logits.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`max_error`, `dtype`。

- [score-7b-v1-selected-logits.json](score-7b-v1-selected-logits.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`max_error`, `dtype`。

- [score-smoke-candidate-selected-logits.json](score-smoke-candidate-selected-logits.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`max_error`, `dtype`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
