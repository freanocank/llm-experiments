# analysis — 示例数量补测的行为指标、文章引用与核查

[English](README.md) | 中文

<!-- directory-readme: v1 -->

示例数量补测的行为指标、文章引用与核查。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [interpretation.json](interpretation.json) — 阅读保存输出后整理的发现、案例对照与结论记录。字段包括：`review_method`, `main_findings`, `case_comparisons`, `semantic_discussion`, `conclusions`。

- [layout_validation.json](layout_validation.json) — 已保存的检查项与结果；不是新的验证执行。字段包括：`browser`, `main_article_opened`, `widths_checked`, `horizontal_overflow_detected`, `images_loaded`, `images_expected`。

- [manuscript_excerpts.json](manuscript_excerpts.json) — 文章引用片段与对应生成记录的关联。

- [manuscript_validation.json](manuscript_validation.json) — 已保存的检查项与结果；不是新的验证执行。字段包括：`article_sha256`, `appendix_sha256`, `experiment_output_sha256`, `old_short_counts`, `excerpt_count`, `all_excerpts_exact`。

- [metric_algorithm_check.json](metric_algorithm_check.json) — 重复检测算法与参考实现的合成序列核对结果。字段包括：`passed`, `seed`, `synthetic_sequences`, `reference`。

- [migration.json](migration.json) — 搬迁前后路径、文件数量与字节一致性记录。字段包括：`from`, `to`, `source_removed`, `file_count`, `all_file_hashes_identical`, `file_sha256`。

- [output_review.md](output_review.md) — 将重复段压缩展示的审读视图，原始输出另存。

- [实验报告.md](%E5%AE%9E%E9%AA%8C%E6%8A%A5%E5%91%8A.md) — 0／1／8 组示例补测的设计、指标、全量结果与边界。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本目录材料需要结合所属实验的计划、来源与报告阅读。此 README 是后补的目录说明，不是重新运行或验证结果的记录。

[返回上一级说明](../README_ZH.md)
