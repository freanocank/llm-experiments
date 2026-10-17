# 停止与循环：机制研究

[English](README.md) | 中文

<!-- directory-readme: v1 -->

首轮研究译词后停止、状态替换及循环历史；FFN 候选抑制和注意力追查分别保留在自己的子目录，独立报告条件与限制。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- [analysis/](analysis/README_ZH.md) — 首轮停止选择、循环历史及状态替换的派生分析。

- [attention_history/](attention_history/README.md) — 重复历史屏蔽与位置恢复的第二轮研究。

- [code/](code/README_ZH.md) — 本批次的执行与分析代码。

- [docs/](docs/README_ZH.md) — 项目说明、方法与学习资料。

- [figures/](figures/README_ZH.md) — 首轮机制研究的图表与矢量图源。

- [frozen/](frozen) — 运行前冻结的来源、计划与执行代码。

- [neuron_pilot/](neuron_pilot/README_ZH.md) — FFN 候选抑制补测，含控制失配审计。

- [references/](references/README_ZH.md) — 参考论文或用户提供的材料。

- [runs/](runs/README_ZH.md) — 首轮 Base／Instruct 原始运行记录。

- [support/](support/README_ZH.md) — 制作、核查和复算辅助材料。

## 本目录文件

- [COMPLETION.json](COMPLETION.json) — 该批次记录的完成范围与未解决限制。字段包括：`status`, `completed_utc`, `entry_point`, `all_planned_model_runs`, `mps_released`, `primary_validation`。

- [PLAN.md](PLAN.md) — 执行前的研究问题、条件与比较方案。

- [REPORT.md](REPORT.md) — 所属批次的报告；范围和限制以正文为准。

- [behavior_audit.jsonl](behavior_audit.jsonl) — 来源输出的首行、长度、停止与循环判据审读记录。字段包括：`source_id`, `variant`, `term`, `shots`, `first_line`, `output_tokens`。

- [delivery_manifest.json](delivery_manifest.json) — 所属运行、来源或交付内容的身份与追溯信息。字段包括：`created_utc`, `files`。

- [source_manifest.json](source_manifest.json) — 所属运行、来源或交付内容的身份与追溯信息。字段包括：`created_utc`, `source_dir`, `release`, `files`, `checks`, `probes_sha256`。

- [validation.json](validation.json) — 已保存的检查项与结果；不是新的验证执行。字段包括：`validated_utc`, `status`, `behavior_rows`, `observation_specs`, `observations_run`, `observation_skips`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

首轮按照 PLAN.md → frozen/ → runs/ → analysis/ → REPORT.md 阅读。neuron_pilot/ 是 FFN 补测，attention_history/ 是后续历史屏蔽与注意力头研究；后续批次不由首轮 COMPLETION.json 统一验收。code/common.py 的当前来源路径已随目录维护调整，冻结代码与历史哈希保持不变。

新行为交叉对照从[行为研究入口](../behavioral_baseline/README_ZH.md)阅读。它的 16 条主生成与 4 项实现核对，和本目录 frozen/ 中引用的历史行为批次分开，不算新增内部干预样本。

[返回上一级说明](../README_ZH.md)
