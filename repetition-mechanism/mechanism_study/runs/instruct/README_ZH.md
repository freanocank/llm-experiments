# instruct — Instruct 模型的原始生成、探针和替换结果

[English](README.md) | 中文

<!-- directory-readme: v1 -->

Instruct 模型的原始生成、探针和替换结果。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- `vectors/` — 本地张量附件，不随普通 Git 克隆。

## 本目录文件

- [loop_history.jsonl](loop_history.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`probe_id`, `record_id`, `term`, `shots`, `variant`, `copies`。

- [loop_inputs.jsonl](loop_inputs.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`key`, `record_id`, `copies`, `history_control`, `prompt_token_ids`, `suffix_token_ids`。

- [observations.jsonl](observations.jsonl) — 逐条观测结果；实际字段和测量范围取决于所属批次。字段包括：`record_id`, `variant`, `family`, `prompt_style`, `term`, `shots`。

- [patch_baselines.jsonl](patch_baselines.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`pair_id`, `target`, `source`, `next`, `generated_token_ids`, `gen`。

- [patch_design.jsonl](patch_design.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`pair_id`, `target`, `source`, `same_class_donor`, `same_class_rule`。

- [patches.jsonl](patches.jsonl) — 逐条状态替换／干预结果。字段包括：`patch_id`, `pair_id`, `target`, `source`, `block`, `arm`。

- [run_manifest.json](run_manifest.json) — 所属运行、来源或交付内容的身份与追溯信息。字段包括：`family`, `created_utc`, `release`, `source_manifest_sha256`, `plan_sha256`, `code_sha256`。

- [status.json](status.json) — 所属批次的进度或状态快照。字段包括：`status`, `pid`, `family`, `completed_utc`, `elapsed_seconds`, `output_sha256`。

- [vector_manifest.json](vector_manifest.json) — 所属运行、来源或交付内容的身份与追溯信息。字段包括：`qwen7b_instruct_plain__support__shots0__prompt_end.pt`, `qwen7b_instruct_plain__support__shots8__prompt_end.pt`, `qwen7b_instruct_plain__support__shots8__fixed_answer.pt`, `qwen7b_instruct_plain__craft__shots0__loop_4.pt`, `qwen7b_instruct_plain__craft__shots1__prompt_end.pt`, `qwen7b_instruct_plain__craft__shots8__loop_1.pt`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
