# results — 各批次结果及其证据

[English](README.md) | 中文

<!-- directory-readme: v1 -->

2026 年 12 月 12 日的四批实验从示例如何影响选义出发，先在旧题和新词上检验预测方法，再看第一、二名的分差能否预示下一次翻译的首词元变化。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- [runner_up_20261212/](runner_up_20261212/README_ZH.md) — 96 个新词、384 个句子和两款模型的 7,680 次生成，附逐句复核页和离线复算脚本。

- [alert_transfer_20261212/](alert_transfer_20261212/README_ZH.md) — 60 个新目标词的预测迁移检验，含早期分数和留出测试。

- [alert_shift_20261212/](alert_shift_20261212/README_ZH.md) — 四次译词相同后更换示例，含 960 条新生成和可筛选对照。

- [paired_senses_20261212/](paired_senses_20261212/README_ZH.md) — 30 个名词、60 对语境的选义实验和自动分析。

- [analysis/](analysis/README_ZH.md) — 已有测量的汇总与自然生成记录。

- [archive/](archive) — 更早版本的结果快照。

- [article_factorial_20260918/](article_factorial_20260918/README_ZH.md) — 早期 Base／Instruct × 输入格式文章实验。

- [article_longgen_20260918/](article_longgen_20260918/README_ZH.md) — 早期长生成窗口的文章案例。

- [baseline/](baseline/README_ZH.md) — 逐层读数及候选分数的历史基线。

- [completion/](completion/README_ZH.md) — 缺失测量补齐、重新验证与机制分析。

- [documentation_20260917/](documentation_20260917/README_ZH.md) — 教学演示的真实输出及文档迁移检查。

- [four_questions_20260918/](four_questions_20260918/README.md) — 候选分数、实际输出与替换的四问补测。

- [logit_lens/](logit_lens/README_ZH.md) — 早期词表读数目录；当前为空。

- [logs/](logs/README_ZH.md) — 运行、下载与报错的原始终端日志。

- [patching/](patching/README_ZH.md) — 内部状态替换结果及其分片。

- [position_controls_20260918/](position_controls_20260918/README.md) — 术语位置与回答位置的替换对照。

- [repair_20260917/](repair_20260917) — 历史修复、修改前副本与检查证据。

- [replication_20260918/](replication_20260918/README.md) — 多语境、跨模型的复验批次。

- `resid/` — 残差状态的本地张量附件。

- [smoke/](smoke/README_ZH.md) — 小规模技术试跑记录。

- [void/](void/README_ZH.md) — 作废批次与原因说明，留作追溯。

## 本目录文件

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

每个批次的计划、报告和状态各自对应，保留修复前后及作废记录以便追溯。`position_controls_20260918/`、`replication_20260918/` 和 `four_questions_20260918/` 是不同问题的补测；不要按目录名中的 final、complete 或单个 PASS 推断整个项目已验证。

[返回上一级说明](../README_ZH.md)
