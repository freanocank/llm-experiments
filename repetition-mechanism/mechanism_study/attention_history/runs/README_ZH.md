# runs — 按模型或批次保存的原始运行

[English](README.md) | 中文

<!-- directory-readme: v1 -->

按模型或批次保存的原始运行。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [calibrations.jsonl](calibrations.jsonl) — 校准和原路径一致性检查的逐条记录。字段包括：`record_id`, `mode`, `onset`, `loop_start`, `period`, `max_abs_logit_error`。

- `qwen7b_instruct_plain__craft__shots0__attention.pt` — 张量／内部状态附件；本地保留，不由文件名推断具体形状。

- `qwen7b_instruct_plain__craft__shots1__attention.pt` — 张量／内部状态附件；本地保留，不由文件名推断具体形状。

- `qwen7b_instruct_plain__craft__shots8__attention.pt` — 张量／内部状态附件；本地保留，不由文件名推断具体形状。

- `qwen7b_instruct_plain__support__shots0__attention.pt` — 张量／内部状态附件；本地保留，不由文件名推断具体形状。

- [run_manifest.json](run_manifest.json) — 所属运行、来源或交付内容的身份与追溯信息。字段包括：`created_utc`, `model_path`, `identity`, `parent_delivery_sha256`, `required_parent_sources_sha256`, `parent_layout_note`。

- [status.json](status.json) — 所属批次的进度或状态快照。字段包括：`status`, `completed_utc`, `elapsed_seconds`, `output_sha256`。

- [trials.jsonl](trials.jsonl) — 逐项对照或干预的原始试验结果。字段包括：`trial_id`, `record_id`, `term`, `shots`, `group`, `mode`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

这些文件保留所属运行的数据或过程。文件名、模型、条件和批次需要一起核对；原始输入输出保持不变，新的运行另建目录。

[返回上一级说明](../README.md)
