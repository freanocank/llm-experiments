# summaries — 所属实验的子批次或辅助材料；具体内容见本目录文件说明

[English](README.md) | 中文

<!-- directory-readme: v1 -->

所属实验的子批次或辅助材料；具体内容见本目录文件说明。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [candidate_scores.csv](candidate_scores.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`source`, `condition`, `metric`, `n`, `mean`, `positive_fraction`。

- [freegen_literal_v2.json](freegen_literal_v2.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`freegen_freegen-14bi.jsonl`, `freegen_completion-14bi-missing1353-v1.jsonl`。

- [lens_curves.csv](lens_curves.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`source`, `condition`, `layer`, `n`, `mean_margin`。

- [paired_condition_differences.csv](paired_condition_differences.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`source`, `comparison`, `n_paired_terms`, `mean_difference`。

- [patching.json](patching.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`completion-7b-patch-v2.jsonl`, `completion-15b-patch-v2.jsonl`。

- [primary_readout.csv](primary_readout.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`source`, `condition`, `n`, `mean_margin`。

- [wordlevel_exp224-7b.literal-v2.jsonl](wordlevel_exp224-7b.literal-v2.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `prompt_len`, `term_end`, `cand_everyday`。

- [wordlevel_exp224.literal-v2.jsonl](wordlevel_exp224.literal-v2.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `prompt_len`, `term_end`, `n_tok_everyday`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
