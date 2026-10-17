# processed — 构造后的实验输入与概况

[English](README.md) | 中文

<!-- directory-readme: v1 -->

构造后的实验输入与概况。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- [versions/](versions/README_ZH.md) — 所属实验的子批次或辅助材料；具体内容见本目录文件说明。

## 本目录文件

- [dataset.jsonl](dataset.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`term`, `condition`, `sentence`, `prompt`, `cand_everyday`, `cand_gaming`。

- [dataset_summary.json](dataset_summary.json) — 从已有记录整理的汇总。字段包括：`units`, `content_hash`, `versions_kept`, `terms`, `fewshot`, `by_condition`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

这些文件保留所属运行的数据或过程。文件名、模型、条件和批次需要一起核对；原始输入输出保持不变，新的运行另建目录。

[返回上一级说明](../README_ZH.md)
