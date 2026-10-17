# runs — 按模型或批次保存的原始运行

[English](README.md) | 中文

<!-- directory-readme: v1 -->

按模型或批次保存的原始运行。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [run_manifest.json](run_manifest.json) — 所属运行、来源或交付内容的身份与追溯信息。字段包括：`created_utc`, `k`, `seeds`, `probe_seeds`, `parent_manifest_sha256`, `inputs_sha256`。

- [status.json](status.json) — 所属批次的进度或状态快照。字段包括：`status`, `updated_utc`, `error`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

这些文件保留所属运行的数据或过程。文件名、模型、条件和批次需要一起核对；原始输入输出保持不变，新的运行另建目录。

[返回上一级说明](../README_ZH.md)
