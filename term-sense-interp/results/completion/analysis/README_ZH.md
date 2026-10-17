# analysis — 结果分析、派生指标与汇总表

[English](README.md) | 中文

<!-- directory-readme: v1 -->

结果分析、派生指标与汇总表。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [build_review.py](build_review.py) — 脚本；作者说明：保存本轮AI辅助审阅意见；原抽样和人工待审栏不改。。

- [paired_recomputed.csv](paired_recomputed.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`source`, `metric`, `comparison`, `n_paired_terms`, `mean_difference`, `median_difference`。

- [recompute.py](recompute.py) — 脚本；作者说明：只读复算已完成结果；仅向本目录写分析表，不加载模型。。

- [recompute.stdout.txt](recompute.stdout.txt) — 已保存的标准输出。

- [review30_ai_v1.csv](review30_ai_v1.csv) — 该批次的逐项或汇总结果表；列名保存在文件首行。字段包括：`case_id`, `term`, `sentence`, `everyday_candidate`, `gaming_candidate`, `generation`。

- [review30_ai_v1.json](review30_ai_v1.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`review_type`, `scope`, `source_sha256`, `key_sha256`, `counts`, `extra_lines_count`。

- [review30_ai_v1.md](review30_ai_v1.md) — 说明、分析或历史文档；按所属目录和正文区分。

- [verification.json](verification.json) — 结构化配置或辅助记录；未凭文件名推断字段含义。字段包括：`source_hashes`, `candidate_checks`, `existing_summary_tables_match`, `excluded_terms`, `analysis_script_sha256`。

- [结果解读.md](%E7%BB%93%E6%9E%9C%E8%A7%A3%E8%AF%BB.md) — 说明、分析或历史文档；按所属目录和正文区分。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
