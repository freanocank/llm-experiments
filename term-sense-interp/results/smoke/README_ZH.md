# smoke — 小规模技术试跑记录

[English](README.md) | 中文

<!-- directory-readme: v1 -->

小规模技术试跑记录。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [smoke15b.jsonl](smoke15b.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [smoke15b_meta.json](smoke15b_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `lens_selfcheck_max_abs_diff`。

- [smoke7b.jsonl](smoke7b.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [smoke7b2.jsonl](smoke7b2.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `shift_type`, `genre`, `zh_first_char_distinct`, `cand_everyday`。

- [smoke7b2_meta.json](smoke7b2_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `loader`。

- [smoke7b_meta.json](smoke7b_meta.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`model`, `device`, `dtype`, `n_layers`, `units`, `loader`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
