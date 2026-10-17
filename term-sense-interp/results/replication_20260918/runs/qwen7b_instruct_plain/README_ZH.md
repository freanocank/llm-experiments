# qwen7b_instruct_plain — 所属实验的子批次或辅助材料；具体内容见本目录文件说明

[English](README.md) | 中文

<!-- directory-readme: v1 -->

所属实验的子批次或辅助材料；具体内容见本目录文件说明。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- `vectors/` — 本地张量附件，不随普通 Git 克隆。

## 本目录文件

- [observations.checks.json](observations.checks.json) — 程序检查的保存结果。字段包括：`self_margin_delta`, `self_generated_equal`, `reference_margin_delta`, `reference_top1_equal`, `technical_only`, `teacher_forced_first_logit_errors`。

- [observations.jsonl](observations.jsonl) — 逐条观测结果；实际字段和测量范围取决于所属批次。字段包括：`record_id`, `term`, `condition`, `sentence`, `prompt`, `prompt_token_ids`。

- [observations.launch.json](observations.launch.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`args`, `pid`, `started_utc`。

- `observations.lock` — 运行互斥锁；不是实验结果。

- [observations.log](observations.log) — 程序终端输出，包含进度或报错证据。

- [observations.run.json](observations.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [observations.status.json](observations.status.json) — 所属批次的进度或状态快照。字段包括：`status`, `pid`, `completed`, `expected`, `elapsed_seconds`, `updated_utc`。

- [patches.checks.json](patches.checks.json) — 程序检查的保存结果。字段包括：`self_margin_delta`, `self_generated_equal`, `reference_margin_delta`, `reference_top1_equal`, `technical_only`。

- [patches.jsonl](patches.jsonl) — 逐条状态替换／干预结果。字段包括：`record_id`, `term`, `condition`, `sentence`, `prompt`, `prompt_token_ids`。

- [patches.launch.json](patches.launch.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`args`, `pid`, `started_utc`。

- `patches.lock` — 运行互斥锁；不是实验结果。

- [patches.log](patches.log) — 程序终端输出，包含进度或报错证据。

- [patches.run.json](patches.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [patches.status.json](patches.status.json) — 所属批次的进度或状态快照。字段包括：`status`, `pid`, `completed`, `expected`, `elapsed_seconds`, `updated_utc`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
