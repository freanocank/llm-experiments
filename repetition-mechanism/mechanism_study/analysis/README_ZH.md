# analysis — 首轮停止选择、循环历史及状态替换的派生分析

[English](README.md) | 中文

<!-- directory-readme: v1 -->

首轮停止选择、循环历史及状态替换的派生分析。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 本目录文件

- [activation_differences.csv](activation_differences.csv) — 示例数量条件之间各层状态的距离、夹角余弦与范数。字段包括：`family`, `style`, `term`, `shots_a`, `shots_b`, `block`。

- [cached_vs_prefill.csv](cached_vs_prefill.csv) — 相同历史下缓存解码与整段重算的逐案例比较。字段包括：`probe_id`, `record_id`, `copies`, `prefix_tokens`, `cached_next_id`, `cached_next_text`。

- [cached_vs_prefill.json](cached_vs_prefill.json) — 缓存解码与整段重算的差异汇总及比较限制。字段包括：`created_utc`, `source`, `identical_history_comparisons`, `next_token_disagreements`, `complete_next_cycles_comparable`, `natural_trace_nonmonotonic_cases`。

- [derived_results.json](derived_results.json) — 分析脚本生成的派生指标与结果。

- [fixed_answer_readouts.csv](fixed_answer_readouts.csv) — 固定译词之后的停止概率与候选词元读数。字段包括：`record_id`, `family`, `style`, `term`, `shots`, `fixed_answer`。

- [loop_activation_differences.csv](loop_activation_differences.csv) — 不同循环历史长度之间的逐层状态差异。字段包括：`record_id`, `block`, `l2_distance`, `cosine`, `norm_1`, `norm_8`。

- [loop_history_results.csv](loop_history_results.csv) — 循环历史长度及对照条件下的概率和续写结果。字段包括：`record_id`, `variant`, `term`, `shots`, `copies`, `history_control`。

- [loop_probability_increases.csv](loop_probability_increases.csv) — 增加历史副本后循环词元概率升高的占比。字段包括：`record_id`, `from_copies`, `to_copies`, `fraction_tokens_probability_increased`。

- [natural_readouts.csv](natural_readouts.csv) — 自然生成位置的首行、结束概率与最高分词元。字段包括：`record_id`, `kind`, `first_line`, `eos_probability`, `top_token`, `top_is_eos`。

- [patch_results.csv](patch_results.csv) — 内部状态替换各条件的读数、生成和停止结果。字段包括：`patch_id`, `pair_id`, `target`, `source`, `block`, `arm`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

这里只保存首轮停止选择、循环历史和状态替换的派生分析。图表与 REPORT.md 使用这些结果，FFN 与注意力批次的分析在各自目录。

[返回上一级说明](../README_ZH.md)
