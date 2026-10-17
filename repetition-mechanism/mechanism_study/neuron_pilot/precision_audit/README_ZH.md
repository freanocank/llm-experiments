# precision_audit — 随机幅度匹配控制的事后数值审计

[English](README.md) | 中文

<!-- directory-readme: v1 -->

随机幅度匹配控制的事后数值审计。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [execution_code.py](execution_code.py) — 脚本；作者说明：Post-run numerical audit of one control that failed relative norm tolerance.。

- [global_position_norms.jsonl](global_position_norms.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`step`, `target_global_norm`, `actual_global_norm`, `relative_error`。

- [layer_position_norms.jsonl](layer_position_norms.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`block`, `step`, `target_norm`, `actual_norm`, `original_random_norm`, `relative_error`。

- [summary.json](summary.json) — 从已有记录整理的汇总。字段包括：`created_utc`, `record_id`, `arm`, `k`, `generated_sequence_reproduced`, `positions`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
