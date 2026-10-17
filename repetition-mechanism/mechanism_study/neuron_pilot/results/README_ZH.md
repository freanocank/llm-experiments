# results — 各批次结果及其证据

[English](README.md) | 中文

<!-- directory-readme: v1 -->

各批次结果及其证据。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [baselines.jsonl](baselines.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`kind`, `record_id`, `generated_token_ids`, `gen`, `trace`, `stop_reason`。

- [chat_trials.jsonl](chat_trials.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`heldout`, `selection_id`, `k`, `arm`, `mode`, `seed`。

- [discovery.jsonl](discovery.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`record_id`, `onset`, `cycle`, `pre_window`, `post_window`, `vector_file`。

- [loop_trials.jsonl](loop_trials.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`heldout`, `selection_id`, `k`, `arm`, `mode`, `seed`。

- [qwen7b_instruct_plain__craft__shots0__k1024__selection.json](qwen7b_instruct_plain__craft__shots0__k1024__selection.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`heldout`, `training_records`, `k`, `candidate_definition`, `candidates`, `layer_counts`。

- [qwen7b_instruct_plain__craft__shots0__k128__selection.json](qwen7b_instruct_plain__craft__shots0__k128__selection.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`heldout`, `training_records`, `k`, `candidate_definition`, `candidates`, `layer_counts`。

- [qwen7b_instruct_plain__craft__shots1__k1024__selection.json](qwen7b_instruct_plain__craft__shots1__k1024__selection.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`heldout`, `training_records`, `k`, `candidate_definition`, `candidates`, `layer_counts`。

- [qwen7b_instruct_plain__craft__shots1__k128__selection.json](qwen7b_instruct_plain__craft__shots1__k128__selection.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`heldout`, `training_records`, `k`, `candidate_definition`, `candidates`, `layer_counts`。

- [qwen7b_instruct_plain__craft__shots8__k1024__selection.json](qwen7b_instruct_plain__craft__shots8__k1024__selection.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`heldout`, `training_records`, `k`, `candidate_definition`, `candidates`, `layer_counts`。

- [qwen7b_instruct_plain__craft__shots8__k128__selection.json](qwen7b_instruct_plain__craft__shots8__k128__selection.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`heldout`, `training_records`, `k`, `candidate_definition`, `candidates`, `layer_counts`。

- [run.log](run.log) — 程序终端输出，包含进度或报错证据。

- [run_manifest.json](run_manifest.json) — 所属运行、来源或交付内容的身份与追溯信息。字段包括：`created_utc`, `release`, `model_path`, `identity`, `torch`, `transformers`。

- [status.json](status.json) — 所属批次的进度或状态快照。字段包括：`status`, `completed_utc`, `elapsed_seconds`, `output_sha256`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

这些文件保留所属运行的数据或过程。文件名、模型、条件和批次需要一起核对；原始输入输出保持不变，新的运行另建目录。

[返回上一级说明](../README_ZH.md)
