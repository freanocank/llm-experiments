# completion — 缺失测量补齐、重新验证与机制分析

[English](README.md) | 中文

<!-- directory-readme: v1 -->

缺失测量补齐、重新验证与机制分析。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- [analysis/](analysis/README_ZH.md) — 结果分析、派生指标与汇总表。

- [code/](code/README_ZH.md) — 本批次的执行与分析代码。

- [evidence/](evidence/README_ZH.md) — 已封存文件的完整性清单。

- [frozen/](frozen) — 冻结的输入、计划或执行代码。

- [interpretability/](interpretability/README_ZH.md) — 所属实验的子批次或辅助材料；具体内容见本目录文件说明。

- [logs/](logs/README_ZH.md) — 所属实验的子批次或辅助材料；具体内容见本目录文件说明。

- [saved_wordlevel_rejudged/](saved_wordlevel_rejudged/README_ZH.md) — 所属实验的子批次或辅助材料；具体内容见本目录文件说明。

- [summaries/](summaries/README_ZH.md) — 所属实验的子批次或辅助材料；具体内容见本目录文件说明。

## 本目录文件

- [FINAL_REPORT.md](FINAL_REPORT.md) — 所属批次的报告；范围和限制以正文为准。

- [REPORT.md](REPORT.md) — 所属批次的报告；范围和限制以正文为准。

- [finalize.py](finalize.py) — Python 工具；具体职责需结合代码确认。

- [freegen_14bi_combined_view.literal-v2.jsonl](freegen_14bi_combined_view.literal-v2.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `cand_everyday`, `cand_gaming`, `gen`。

- [plan.json](plan.json) — 运行配置、条件和输入来源。

- [rejudge_saved_wordlevel.py](rejudge_saved_wordlevel.py) — Python 工具；具体职责需结合代码确认。

- [score-05b-v1.jsonl](score-05b-v1.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `cand_everyday`, `cand_gaming`, `everyday_logprobs`, `everyday_token_ids`。

- `score-05b-v1.lock` — 运行互斥锁；不是实验结果。

- [score-05b-v1.run.json](score-05b-v1.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [score-14b-v1.jsonl](score-14b-v1.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `cand_everyday`, `cand_gaming`, `everyday_logprobs`, `everyday_token_ids`。

- `score-14b-v1.lock` — 运行互斥锁；不是实验结果。

- [score-14b-v1.run.json](score-14b-v1.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [score-15b-v1.jsonl](score-15b-v1.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `cand_everyday`, `cand_gaming`, `everyday_logprobs`, `everyday_token_ids`。

- `score-15b-v1.lock` — 运行互斥锁；不是实验结果。

- [score-15b-v1.run.json](score-15b-v1.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [score-7b-v1.jsonl](score-7b-v1.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `cand_everyday`, `cand_gaming`, `everyday_logprobs`, `everyday_token_ids`。

- `score-7b-v1.lock` — 运行互斥锁；不是实验结果。

- [score-7b-v1.run.json](score-7b-v1.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [score-smoke-candidate.jsonl](score-smoke-candidate.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `cand_everyday`, `cand_gaming`, `everyday_logprobs`, `everyday_token_ids`。

- `score-smoke-candidate.lock` — 运行互斥锁；不是实验结果。

- [score-smoke-candidate.run.json](score-smoke-candidate.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [status.json](status.json) — 所属批次的进度或状态快照。字段包括：`state`, `supervisor_pid`, `started_at`, `jobs`, `model_serial`, `no_dsh`。

- `supervisor.lock` — 运行互斥锁；不是实验结果。

- [verify_results.py](verify_results.py) — 脚本；作者说明：Independent, read-only result checks and derived tables, outside run-bound code.。

- [wordlevel_completion-score-smoke-reference.jsonl](wordlevel_completion-score-smoke-reference.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `prompt_len`, `term_end`, `cand_everyday`。

- `wordlevel_completion-score-smoke-reference.lock` — 运行互斥锁；不是实验结果。

- [wordlevel_completion-score-smoke-reference.run.json](wordlevel_completion-score-smoke-reference.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
