# runs — 按模型或批次保存的原始运行

[English](README.md) | 中文

<!-- directory-readme: v1 -->

按模型或批次保存的原始运行。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [probe_inputs.json](probe_inputs.json) — 用于独立选头的合成序列词元池与探针输入。字段包括：`pool_token_ids`, `probes`。

- `probe_scores.pt` — 张量／内部状态附件；本地保留，不由文件名推断具体形状。

- [run_manifest.json](run_manifest.json) — 所属运行、来源或交付内容的身份与追溯信息。字段包括：`created_utc`, `k`, `seeds`, `probe_seeds`, `parent_manifest_sha256`, `inputs_sha256`。

- [selection_k24.json](selection_k24.json) — 指定数量的候选注意力头、得分与随机对照集合。字段包括：`k`, `candidates`, `heads`, `random_sets`。

- [selection_k8.json](selection_k8.json) — 指定数量的候选注意力头、得分与随机对照集合。字段包括：`k`, `candidates`, `heads`, `random_sets`。

- [status.json](status.json) — 所属批次的进度或状态快照。字段包括：`status`, `completed_utc`, `elapsed_seconds`, `output_sha256`。

- [trials.jsonl](trials.jsonl) — 逐项对照或干预的原始试验结果。字段包括：`trial_id`, `record_id`, `k`, `arm`, `mode`, `seed`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

这些文件保留所属运行的数据或过程。文件名、模型、条件和批次需要一起核对；原始输入输出保持不变，新的运行另建目录。

[返回上一级说明](../README_ZH.md)
