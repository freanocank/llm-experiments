# head_followup — 先用合成序列选头，再检验自然循环

[English](README.md) | 中文

<!-- directory-readme: v1 -->

先用合成序列选头，再检验自然循环。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- [code/](code/README_ZH.md) — 本批次的执行与分析代码。

- [frozen/](frozen) — 冻结的输入、计划或执行代码。

- [runs/](runs/README_ZH.md) — 按模型或批次保存的原始运行。

- [startup_failed_path_check/](startup_failed_path_check/README_ZH.md) — 路径检查失败的首次启动留档。

## 本目录文件

- [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json) — 模型资源释放的记录。字段包括：`released`, `completed_utc`。

- [PLAN.md](PLAN.md) — 执行前的研究问题、条件与比较方案。

- [analysis.log](analysis.log) — 程序终端输出，包含进度或报错证据。

- [derived_results.json](derived_results.json) — 分析脚本生成的派生指标与结果。字段包括：`validation`, `comparisons`, `phase_comparisons`, `trials`。

- [head_comparisons.csv](head_comparisons.csv) — 候选头干预与假干预、随机头对照的逐案例比较。字段包括：`record_id`, `k`, `sham_prefix`, `target_prefix`, `target_eos`, `random_prefixes`。

- [phase_comparisons.csv](phase_comparisons.csv) — 目标相位恢复与其他相位恢复的逐案例比较。字段包括：`record_id`, `target_prefix`, `target_eos`, `other_phase_prefixes`, `selective_vs_all_three`。

- [run.log](run.log) — 程序终端输出，包含进度或报错证据。

- [selected_heads.csv](selected_heads.csv) — 合成序列选出的注意力头编号、排名和得分。字段包括：`k`, `rank`, `block`, `head_zero_based`, `score`。

- [trial_results.csv](trial_results.csv) — 逐项干预的完整文本、循环延续长度与停止读数。字段包括：`record_id`, `k`, `arm`, `seed`, `original_cycle_prefix_tokens`, `eos`。

- [validation.json](validation.json) — 已保存的检查项与结果；不是新的验证执行。字段包括：`status`, `validated_utc`, `trials`, `shams_exact`, `probe_sequences`, `scored_heads`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

本批先通过合成复制探针筛选候选注意力头，再检验自然循环中的干预行为。`selected_heads.csv` 解释选头，`trial_results.csv` 保存逐项结果，其他比较表汇总目标与控制条件。首次启动的路径失败记录单独保留。

[返回上一级说明](../README.md)
