# 1.5B模长／方向恢复

[English](README.md) | 中文

完成1068条条件记录；24,020项独立数值／设计核查通过。沿用60条已暴露合成句，不是新的独立留出集。独立人工盲评未做，未声称稳定质量提升。

[合并结果解读](../../extension_reports/2026-10-17/README_ZH.md)

| 直接子项 | 内容 |
|---|---|
| [frozen/](frozen/protocol.json) | 推理前冻结的方案、代码、样本、模型身份与位置表 |
| [results.jsonl](results.jsonl) | 逐条原始输出、概率与hook记录 |
| [status.json](status.json) | 实际完成数量与时间 |
| [runtime.json](runtime.json) | 实际环境、生成配置和FP32计算记录 |
| [taskability.json](taskability.json) | 探索基线形式准入；不按正确义项筛选 |
| [technical-checks.json / .jsonl](technical-checks.json) | 执行中数值门槛与缓存检查 |
| [independent-audit.json](independent-audit.json) | 独立设计、分词、首logits与恢复几何核查 |
| [analysis_v1/](analysis_v1/README_ZH.md) | 封存的描述性汇总、全部输出复核表和PNG/SVG图 |
| [arrays/](arrays/README_ZH.md) | 本地首logits与恢复向量，不随Git上传 |
| [technical-arrays/](technical-arrays/README_ZH.md) | 本地缓存与完整重算对照数组 |
| [run.log](run.log) | 完整执行日志 |
| [audit.log](audit.log) | 独立核查日志 |
| [run-manifest.json](run-manifest.json) | 冻结输入和最终输出的大小／SHA-256 |
