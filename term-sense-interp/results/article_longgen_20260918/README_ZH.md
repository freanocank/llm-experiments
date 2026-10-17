# article_longgen_20260918 — 早期长生成窗口的文章案例

[English](README.md) | 中文

<!-- directory-readme: v1 -->

早期长生成窗口的文章案例。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- [code/](code/README_ZH.md) — 本批次的执行与分析代码。

- [frozen/](frozen) — 冻结的输入、计划或执行代码。

## 本目录文件

- [observations.jsonl](observations.jsonl) — 逐条观测结果；实际字段和测量范围取决于所属批次。字段包括：`record_id`, `term`, `condition`, `sentence`, `prompt`, `prompt_token_ids`。

- [plan.json](plan.json) — 运行配置、条件和输入来源。字段包括：`purpose`, `max_new_tokens`, `decoding`, `dtype`, `device`, `variants`。

- [run.log](run.log) — 程序终端输出，包含进度或报错证据。

- [status.json](status.json) — 所属批次的进度或状态快照。字段包括：`status`, `pid`, `completed`, `expected`, `max_new_tokens`, `torch`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
