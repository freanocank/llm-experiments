# article_factorial_20260918 — 早期 Base／Instruct × 输入格式文章实验

[English](README.md) | 中文

<!-- directory-readme: v1 -->

早期 Base／Instruct × 输入格式文章实验。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- [code/](code/README_ZH.md) — 本批次的执行与分析代码。

- [frozen/](frozen) — 冻结的输入、计划或执行代码。

## 本目录文件

- [REPORT.md](REPORT.md) — 所属批次的报告；范围和限制以正文为准。

- [analysis.log](analysis.log) — 程序终端输出，包含进度或报错证据。

- [base_chat_observations.jsonl](base_chat_observations.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`record_id`, `term`, `condition`, `sentence`, `prompt`, `prompt_token_ids`。

- [long_examples.jsonl](long_examples.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`record_id`, `term`, `condition`, `sentence`, `prompt`, `prompt_token_ids`。

- [plan.json](plan.json) — 运行配置、条件和输入来源。字段包括：`design`, `common_eos_token_ids`, `decoder`, `long_examples_max_new_tokens`, `aggregate_max_new_tokens`, `aggregate_scope`。

- [run.log](run.log) — 程序终端输出，包含进度或报错证据。

- [short_comparison.jsonl](short_comparison.jsonl) — 早期短窗口对照的生成文本、词元编号和停止记录。字段包括：`variant`, `record_id`, `term`, `generated_token_ids`, `gen`, `stop_reason`。

- [status.json](status.json) — 所属批次的进度或状态快照。字段包括：`status`, `pid`, `updated_utc`, `completed`, `expected`, `output_sha256`。

- [summary.json](summary.json) — 从已有记录整理的汇总。字段包括：`status`, `design`, `common_eos_token_ids`, `short_max_new_tokens`, `long_max_new_tokens`, `short_total`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
