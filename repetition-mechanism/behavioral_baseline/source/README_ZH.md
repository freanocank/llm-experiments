# source — 早期对照与旧稿的来源快照

[English](README.md) | 中文

<!-- directory-readme: v1 -->

早期对照与旧稿的来源快照。

2026-10-17 已取消示例数量对照的独立文章计划。原 article/ 目录的六个文件以原始字节归档到这里，仅作历史资料保留。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [Base与Instruct_示例数量补测修订稿.md](Base与Instruct_示例数量补测修订稿.md) / [HTML](Base与Instruct_示例数量补测修订稿.html) — 已取消独立成文的历史旧稿。

- [实验补充_24份完整输入与输出.md](实验补充_24份完整输入与输出.md) / [HTML](实验补充_24份完整输入与输出.html) — 保留的完整输入输出附录。

- [示例数量旧稿目录说明_EN.md](示例数量旧稿目录说明_EN.md) / [中文](示例数量旧稿目录说明_ZH.md) — 原 article/ 目录说明，作为历史快照保留。

- [REPORT.md](REPORT.md) — 所属批次的报告；范围和限制以正文为准。

- [manifest.json](manifest.json) — 所属运行、来源或交付内容的身份与追溯信息。字段包括：`source_article`, `sha256`, `scope`, `snapshots_sha256`。

- [short_comparison.jsonl](short_comparison.jsonl) — 早期短窗口对照的生成文本、词元编号和停止记录。字段包括：`variant`, `record_id`, `term`, `generated_token_ids`, `gen`, `stop_reason`。

- [summary.json](summary.json) — 从已有记录整理的汇总。字段包括：`status`, `design`, `common_eos_token_ids`, `short_max_new_tokens`, `long_max_new_tokens`, `short_total`。

- [原公众号案例展开稿.md](%E5%8E%9F%E5%85%AC%E4%BC%97%E5%8F%B7%E6%A1%88%E4%BE%8B%E5%B1%95%E5%BC%80%E7%A8%BF.md) — 补测前的公众号文章来源快照。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

这些文件保留所属运行的数据或过程。文件名、模型、条件和批次需要一起核对；原始输入输出保持不变，新的运行另建目录。

[返回上一级说明](../README_ZH.md)
