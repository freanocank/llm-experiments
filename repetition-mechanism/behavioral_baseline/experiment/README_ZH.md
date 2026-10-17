# experiment — 该补测的原始运行、冻结输入与验证

[English](README.md) | 中文

<!-- directory-readme: v1 -->

该补测的原始运行、冻结输入与验证。

本说明只展开当前目录的直接内容；子目录的详细内容从对应 README 继续查看。

## 子目录

- [frozen/](frozen) — 冻结的输入、计划或执行代码。

## 本目录文件

- [HANDOFF_TO_MECHANISM.md](HANDOFF_TO_MECHANISM.md) — 接手说明与任务边界。

- [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json) — 模型资源释放的记录。字段包括：`released`, `status`, `completed`, `released_utc`。

- [analyze.py](analyze.py) — 复算所属批次的指标与检查项。

- [metrics.json](metrics.json) — 按示例数量汇总的行为指标、循环判据与来源指纹。字段包括：`metrics`, `by_shots`, `loop_rule`, `source_sha256`, `analysis_sha256`。

- [observations.jsonl](observations.jsonl) — 逐条观测结果；实际字段和测量范围取决于所属批次。字段包括：`record_id`, `original_record_id`, `variant`, `family`, `prompt_style`, `term`。

- [plan.json](plan.json) — 运行配置、条件和输入来源。字段包括：`created_utc`, `expected`, `research_question`, `counts`, `terms`, `models`。

- [prepare.py](prepare.py) — 构造并冻结运行输入与计划；不要覆盖历史批次。

- [results_table.md](results_table.md) — 保存的逐条件结果表。

- [run.log](run.log) — 程序终端输出，包含进度或报错证据。

- [run.py](run.py) — 执行所属批次的模型实验。

- [status.json](status.json) — 所属批次的进度或状态快照。字段包括：`pid`, `expected`, `completed`, `started_utc`, `plan_sha256`, `torch`。

- [validation.json](validation.json) — 已保存的检查项与结果；不是新的验证执行。字段包括：`status`, `records`, `unique_inputs`, `original_8shot_full_token_matches`, `matched_model_input_pairs`, `all_token_text_roundtrips`。

- `README.md` / `README_ZH.md` — 本目录的英文与中文说明，顶部可切换。

## 阅读与使用

这是前序 0／1／8 组示例实验的原始运行目录。先读 `plan.json` 的条件与设置，再对照 `observations.jsonl`、`status.json` 和 `validation.json`。`prepare.py`、`run.py` 可能写入数据或加载模型；阅读记录不需要运行它们。

[返回上一级说明](../README_ZH.md)
