# Base／Instruct 输入条件与输出行为

[English](README.md) | 中文

<!-- directory-readme: v1 -->

这里保留两个独立批次：旧 24 条 0／1／8 示例补测，以及新 16 条系统提示正文／消息结构交叉对照，另有 4 项实现核对。两批都用 Qwen2.5-7B Base／Instruct 和 craft／support 两个任务。先进入 docs/ 阅读当前证据总览；生成条数不等于独立任务数。

2026-10-17 已取消 0／1／8 示例数量对照的独立文章计划。旧稿和完整输出附录归档至 source/，独立 article/ 目录已删除；实验保留为补充证据。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- [docs/](docs/README_ZH.md) — 当前跨批次总览与引用边界。

- [analysis/](analysis/README_ZH.md) — 示例数量补测的行为指标、文章引用与核查。

- [evidence_package_20260919/](evidence_package_20260919/README.md) — 整理后的完整证据包与文章补测材料。

- [experiment/](experiment/README_ZH.md) — 该补测的原始运行、冻结输入与验证。

- [figures/](figures/README_ZH.md) — 示例数量补测的生成长度图与训练路线示意。

- [scripts/](scripts/README_ZH.md) — 运行、分析及材料构建工具。

- [source/](source/README_ZH.md) — 早期对照、来源快照及已取消文章的旧稿归档。

- [system_prompt_crossover_20260919/](system_prompt_crossover_20260919/README_ZH.md) — 主四组复验与系统提示正文交叉对照：16 条主生成、完整证据与单列实现检查。

## 本目录文件

- [DELIVERY_MANIFEST.json](DELIVERY_MANIFEST.json) — 交付时保存的文件身份快照。字段包括：`status`, `scope`, `generated_records`, `old_control_token_matches`, `plotted_data_rows_verified`, `appendix_html_transcripts_exact`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

system_prompt_crossover_20260919/ 保存本轮 16 条复验与交叉对照。原 A/B 八条与两套历史输出逐 token 一致，四项库前缀核对通过；Instruct 在这两个任务下的空 system 与含 S 聊天输入输出相同，但更简洁不等于译词更合适。语义评价是 Agent 非独立初评。

experiment/ 和 evidence_package_20260919/ 保留旧 24 条示例数量批次，source/ 保存其更早对照和旧稿归档；analysis/、figures/、scripts/ 仍属于旧批。新结果不回写这些历史文件，也不增加独立任务数。这里讨论输出行为，不把行为对照写成内部机制证明。

[返回上一级说明](../README_ZH.md)
