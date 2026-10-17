# 翻译中的残差模长干预

[English](README.md) | 中文

在 decoder block 输入归一化之前，只缩放一个源词残差向量一次。候选完整 log 概率、生成词形、停止行为和后续几何变化分别观察。

已完成：[结果解读](runs/2026-10-17_radial_marked_cpu_fp32_03/analysis_v2/INTERPRETATION_ZH.md)、[统计与图表](runs/2026-10-17_radial_marked_cpu_fp32_03/analysis_v2/README_ZH.md)。通过任务形式准入的1.5B CPU FP32批次包含60条合成样本、1,782条设计记录，独立数值／设计核查通过。目标词缩放改变了7/24或8/24留出输出，未证明稳定译义提升。旧提示任务失败与7B失败单独保留。

| 直接子项 | 用途 |
|---|---|
| [experiment_spec.md](experiment_spec.md) | 原始方案与边界，冻结副本保留原字节 |
| [starter_cases.jsonl](starter_cases.jsonl) | 最初六个对齐样例 |
| [radial_intervention.py](radial_intervention.py) | 单位置、单次、正数径向缩放 hook |
| [prepare_marked_run.py](prepare_marked_run.py)、[case_alignment.py](case_alignment.py) | 新提示、新验证词与单token定位 |
| [prompt_taskability.py](prompt_taskability.py) | 只用探索样例开发提示，保留自动规则失败 |
| [fresh_validation_groups.json](fresh_validation_groups.json) | 24条新验证句，生成前冻结 |
| [test_taskability_gate.py](test_taskability_gate.py) | 2项形式门槛测试，不按正确义项筛样本 |
| [capture_mechanism.py](capture_mechanism.py) | 固定样例完整模块向量与逐层KV测量 |
| [prepare_run.py](prepare_run.py) | 合成样本、token 对齐、固定分集和扫描规则 |
| [model_ops.py](model_ops.py) | 离线推理、完整候选评分、独立 KV 分支 |
| [trace_ops.py](trace_ops.py) | 模块快照与相同前缀缓存检查 |
| [run_experiment.py](run_experiment.py) | 短测门槛、仅探索集选条件、留出位置对照 |
| [diagnose_cache.py](diagnose_cache.py) | 有限数值精度诊断 |
| [validate_run.py](validate_run.py) | 无模型的独立设计、算术与首 token 向量核查 |
| [analyze_run.py](analyze_run.py)、[plot_run.py](plot_run.py) | 描述性配对汇总和独立科研图 |
| [test_radial_intervention.py](test_radial_intervention.py)、[test_run_persistence.py](test_run_persistence.py) | 14 项张量、hook 和失败持久化检查 |
| [runs/](runs/README_ZH.md) | 分别保留完成、失败和中断批次 |
| [diagnostics/](diagnostics/README_ZH.md) | 精度／加载／任务诊断与固定样例机制记录 |

样本和自动词形标签不是人工金标准。候选分差变化本身不代表译义改善；完整 logit 向量留在本地，哈希登记在仓库附件索引。
