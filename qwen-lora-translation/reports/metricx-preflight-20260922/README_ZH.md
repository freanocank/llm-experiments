# MetricX容量与评分器验证

[English](README.md) | 中文

<!-- directory-readme: v1 -->

2026-09-22执行结果：用户已同意新增下载。MetricX权重2,459,348,101字节及配套文件已按固定revision下载并核对哈希；Xet中途停滞后使用进程级HTTP续传，未改全局网络。34项运行检查完成：原官方CPU代码与仅修正decoder输入设备的版本分数完全相同，CPU／MPS最大差1.907e-6。实际使用下载的BF16权重转FP32计算，MPS驱动分配约5.36GB。构造的完整重复译文为543个COMET token，MetricX输入含EOS为786个token，全部送入评分，未截断。8组真实训练文本的删半、重复三遍、无关译文诊断各8／8得分更差；这仅是功能诊断，不能证明全面的语义可靠性，也没有复现原来丢失的失败候选。正式GRPO奖励尚未替换、没有重启正式GRPO训练。

- `__pycache__`
- `check_metricx_coverage.py`
- `check_metricx_runtime.py`
- `coverage-details.json`
- `coverage.json`
- `device-parity.json`
- `device_patch.json`
- `diagnostic-cases.local.json`
- `diagnostic-scores.local.jsonl`
- `metricx_models_device.py`
- `metricx_models_official.py`
- `runtime-result.json`
- `runtime-started.json`

[Parent](../README_ZH.md)
