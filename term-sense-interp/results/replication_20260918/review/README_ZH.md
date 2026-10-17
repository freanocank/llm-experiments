# review — 评审案例、标签及判读规则

[English](README.md) | 中文

<!-- directory-readme: v1 -->

评审案例、标签及判读规则。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [anonymous_cases.jsonl](anonymous_cases.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`case_id`, `term`, `sentence`, `answer_first_line`, `first_line_complete`, `criterion`。

- [labels.json](labels.json) — 输出判读／标签；评审身份与规则见同批 method 文件。字段包括：`e894040f78f1c39c`, `dadae5302027066c`, `b23b03981186a004`, `f5736351fd768a1d`, `ebf58e939cf8d09e`, `584f49d342956e27`。

- [method.json](method.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`created_utc`, `method`, `scope`, `labels_sha256`, `rubric_sha256`, `uncertainty_policy`。

- [private_join.jsonl](private_join.jsonl) — 匿名评审编号与原始案例的内部映射。字段包括：`case_id`, `variant`, `record_id`, `source`。

- [判读说明.md](%E5%88%A4%E8%AF%BB%E8%AF%B4%E6%98%8E.md) — 说明、分析或历史文档；按所属目录和正文区分。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README.md)
