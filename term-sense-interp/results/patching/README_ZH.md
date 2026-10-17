# patching — 内部状态替换结果及其分片

[English](README.md) | 中文

<!-- directory-readme: v1 -->

内部状态替换结果及其分片。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- [batches_completion-15b-patch-v2/](batches_completion-15b-patch-v2/README_ZH.md) — 该运行的原始分片；文件编号用于断点续跑与溯源。

- [batches_completion-7b-patch-v2/](batches_completion-7b-patch-v2/README_ZH.md) — 该运行的原始分片；文件编号用于断点续跑与溯源。

- [batches_dsh001_smoke_patch/](batches_dsh001_smoke_patch/README_ZH.md) — 该运行的原始分片；文件编号用于断点续跑与溯源。

- [batches_exp166/](batches_exp166/README_ZH.md) — 该运行的原始分片；文件编号用于断点续跑与溯源。

- [batches_exp166-7b/](batches_exp166-7b/README_ZH.md) — 该运行的原始分片；文件编号用于断点续跑与溯源。

- [batches_exp219/](batches_exp219/README_ZH.md) — 该运行的原始分片；文件编号用于断点续跑与溯源。

- [batches_exp219-7b/](batches_exp219-7b/README_ZH.md) — 该运行的原始分片；文件编号用于断点续跑与溯源。

- [batches_exp224/](batches_exp224/README_ZH.md) — 该运行的原始分片；文件编号用于断点续跑与溯源。

- [batches_exp224-7b/](batches_exp224-7b/README_ZH.md) — 该运行的原始分片；文件编号用于断点续跑与溯源。

- [batches_qwen2.5-1.5b/](batches_qwen2.5-1.5b/README_ZH.md) — 该运行的原始分片；文件编号用于断点续跑与溯源。

- [batches_qwen2.5-7b/](batches_qwen2.5-7b/README_ZH.md) — 该运行的原始分片；文件编号用于断点续跑与溯源。

## 本目录文件

- [completion-15b-patch-v2.jsonl](completion-15b-patch-v2.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `layer`, `mode`, `design_version`, `source_pos`, `donor_pos`。

- `completion-15b-patch-v2.lock` — 运行互斥锁；不是实验结果。

- [completion-15b-patch-v2.run.json](completion-15b-patch-v2.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。

- [completion-7b-patch-v2.jsonl](completion-7b-patch-v2.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `layer`, `mode`, `design_version`, `source_pos`, `donor_pos`。

- `completion-7b-patch-v2.lock` — 运行互斥锁；不是实验结果。

- [completion-7b-patch-v2.run.json](completion-7b-patch-v2.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。

- [dsh001_smoke_patch.jsonl](dsh001_smoke_patch.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `layer`, `mode`, `design_version`, `source_pos`, `donor_pos`。

- `dsh001_smoke_patch.lock` — 运行互斥锁；不是实验结果。

- [dsh001_smoke_patch.run.json](dsh001_smoke_patch.run.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`signature`, `identity`, `status`, `started_or_resumed_utc`, `completed_units`, `expected_units`。

- [exp166-7b.jsonl](exp166-7b.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `layer`, `mode`, `margin`, `base_margin`, `shift`。

- [exp166.jsonl](exp166.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `layer`, `mode`, `margin`, `base_margin`, `shift`。

- [exp219-7b.jsonl](exp219-7b.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `layer`, `mode`, `margin`, `base_margin`, `shift`。

- [exp219.jsonl](exp219.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `layer`, `mode`, `margin`, `base_margin`, `shift`。

- [exp224-7b.jsonl](exp224-7b.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `layer`, `mode`, `margin`, `base_margin`, `shift`。

- [exp224.jsonl](exp224.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `layer`, `mode`, `margin`, `base_margin`, `shift`。

- [qwen2.5-1.5b.jsonl](qwen2.5-1.5b.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `layer`, `mode`, `margin`, `base_margin`, `shift`。

- [qwen2.5-7b.jsonl](qwen2.5-7b.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `layer`, `mode`, `margin`, `base_margin`, `shift`。

- [summary.json](summary.json) — 从已有记录整理的汇总。字段包括：`exp224`, `exp224-7b`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

这些文件保留所属运行的数据或过程。文件名、模型、条件和批次需要一起核对；原始输入输出保持不变，新的运行另建目录。

[返回上一级说明](../README_ZH.md)
