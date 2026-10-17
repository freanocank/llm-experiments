# analysis_fix_20260918 — 所属实验的子批次或辅助材料；具体内容见本目录文件说明

[English](README.md) | 中文

<!-- directory-readme: v1 -->

所属实验的子批次或辅助材料；具体内容见本目录文件说明。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [analyze.py](analyze.py) — 复算所属批次的指标与检查项。

- [reason.json](reason.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`issue`, `repair`, `old_analyzer_sha256`。

- [validation.json](validation.json) — 已保存的检查项与结果；不是新的验证执行。字段包括：`complete`, `passed`, `errors`, `observations`, `patches`, `vectors`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
