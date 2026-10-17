# neuron_pilot — FFN 候选抑制补测，含控制失配审计

[English](README.md) | 中文

<!-- directory-readme: v1 -->

FFN 候选抑制补测，含控制失配审计。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- [code/](code/README_ZH.md) — 本批次的执行与分析代码。

- [frozen/](frozen) — 冻结的输入、计划或执行代码。

- [precision_audit/](precision_audit/README_ZH.md) — 随机幅度匹配控制的事后数值审计。

- [results/](results/README_ZH.md) — 各批次结果及其证据。

- `vectors/` — 本地张量附件，不随普通 Git 克隆。

## 本目录文件

- [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json) — 模型资源释放的记录。字段包括：`released`, `completed_utc`。

- [PLAN.md](PLAN.md) — 执行前的研究问题、条件与比较方案。

- [REPORT.md](REPORT.md) — 所属批次的报告；范围和限制以正文为准。

- [aggregate_results.csv](aggregate_results.csv) — FFN 各抑制条件及聊天保持检查的汇总。字段包括：`shots`, `k`, `mode`, `trials`, `prefix_min`, `prefix_max`。

- [analysis.log](analysis.log) — 程序终端输出，包含进度或报错证据。

- [analysis_initial_failure.log](analysis_initial_failure.log) — 程序终端输出，包含进度或报错证据。

- [chat_preservation.csv](chat_preservation.csv) — 干预后聊天输出首行、全文与结束行为的保持情况。字段包括：`heldout_shots`, `k`, `arm`, `chat_record`, `original`, `first_line`。

- [control_test.log](control_test.log) — 程序终端输出，包含进度或报错证据。

- [derived_results.json](derived_results.json) — 分析脚本生成的派生指标与结果。字段包括：`validation`, `aggregates`, `target_trials`, `target_chat_changes`。

- [energy_control_failures.json](energy_control_failures.json) — 随机幅度匹配控制未达到数值要求的逐项记录。

- [interpretation.md](interpretation.md) — FFN 补测的观察解释与控制限制。

- [loop_results.csv](loop_results.csv) — FFN 各干预条件下的循环、停止与完整输出。字段包括：`heldout_shots`, `k`, `arm`, `original_cycle_prefix_tokens`, `deviated`, `eos`。

- [precision_audit.log](precision_audit.log) — 程序终端输出，包含进度或报错证据。

- [report_section.md](report_section.md) — 嵌入上级综合报告的 FFN 补测段落。

- [validation.json](validation.json) — 已保存的检查项与结果；不是新的验证执行。字段包括：`status`, `core_checks`, `energy_match_checks`, `energy_failed_loop_trials`, `energy_failed_chat_trials`, `validated_utc`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

FFN 候选抑制补测及其数值审计。先读 `PLAN.md` 和 `REPORT.md`；控制匹配失败记录与 `precision_audit/` 必须随结果一起阅读。原始试验保存在 `results/`，张量在本地 `vectors/`。

[返回上一级说明](../README_ZH.md)
