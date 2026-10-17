# legacy — 早期批次的留档材料

[English](README.md) | 中文

<!-- directory-readme: v1 -->

早期批次的留档材料。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [old_behavior_audit.jsonl](old_behavior_audit.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`source_id`, `variant`, `term`, `shots`, `first_line`, `output_tokens`。

- [old_source_manifest.json](old_source_manifest.json) — 所属运行、来源或交付内容的身份与追溯信息。字段包括：`audited_utc`, `source`, `source_sha256`, `snapshot_sha256`, `model_plan_source`, `model_plan_sha256`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
