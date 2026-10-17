# review — 评审案例、标签及判读规则

[English](README.md) | 中文

<!-- directory-readme: v1 -->

评审案例、标签及判读规则。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [anonymous_cases.jsonl](anonymous_cases.jsonl) — 一行一条的结构化记录；按所属批次说明解释。字段包括：`case_id`, `term`, `sentence`, `answer_first_line`, `first_line_complete`, `criterion`。

- [labels.json](labels.json) — 输出判读／标签；评审身份与规则见同批 method 文件。字段包括：`b405762aa080c9fe`, `720bef047711bb0a`, `793dfecb9edb9fc8`, `b15f795f16af54ec`, `4a4686479c0a27b2`, `7c55319ae6f5faea`。

- [method.json](method.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`status`, `independent_human_review`, `reviewed_fields`, `case_key`, `examples`, `inherited_rubric_clarification`。

- [new_labels_round1.json](new_labels_round1.json) — 输出判读／标签；评审身份与规则见同批 method 文件。字段包括：`9e599e4fa769de71`, `292be69ce1bf4a54`, `7bfd0359fad39319`, `bff0bf498a68a772`, `4b09137a549cbc7e`, `850e2b389d9b12ea`。

- [new_labels_round2.json](new_labels_round2.json) — 输出判读／标签；评审身份与规则见同批 method 文件。字段包括：`68983eb3698dd7c9`, `29c314ffd573d142`, `e29d24061161e6de`, `9f4d866becc8f153`, `d40053f9f7b9d703`, `19fe08d6350916c4`。

- [new_labels_round3.json](new_labels_round3.json) — 输出判读／标签；评审身份与规则见同批 method 文件。字段包括：`6f83f86ed8328f4b`, `f4136a0c0fa96801`, `8a7986ef447c76c6`。

- [new_labels_round4.json](new_labels_round4.json) — 输出判读／标签；评审身份与规则见同批 method 文件。字段包括：`db28de07e2d89787`, `eb0bd6ef400c7623`。

- [new_labels_round5.json](new_labels_round5.json) — 输出判读／标签；评审身份与规则见同批 method 文件。字段包括：`90f8d96deee802b1`, `011df97ada6d92b4`。

- [new_labels_round6.json](new_labels_round6.json) — 输出判读／标签；评审身份与规则见同批 method 文件。字段包括：`cc572e14f277acca`, `9f3cdd9be95fa756`, `f12564d5b495703e`, `045c74754e35985a`, `3a15d084317ad387`, `83eaf69abe5816fa`。

- [pending_cases.jsonl](pending_cases.jsonl) — 一行一条的结构化记录；按所属批次说明解释。

- [private_join.jsonl](private_join.jsonl) — 匿名评审编号与原始案例的内部映射。字段包括：`record_id`, `case_id`, `source`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README.md)
