# 翻译中的残差模长干预

[English](README.md) | 中文

在 decoder block 输入归一化之前，只缩放一个源词残差向量一次。候选完整 log 概率、生成词形、停止行为和后续几何变化分别观察。

首轮已完成：[结果解读](runs/2026-10-17_radial_marked_cpu_fp32_03/analysis_v2/INTERPRETATION_ZH.md)、[统计与图表](runs/2026-10-17_radial_marked_cpu_fp32_03/analysis_v2/README_ZH.md)。通过任务形式准入的1.5B CPU FP32批次包含60条合成样本、1,782条设计记录，独立数值／设计核查通过。目标词缩放改变了7/24或8/24留出输出，未证明稳定译义提升。旧提示任务失败与7B失败单独保留。

扩展已完成：[三项扩展结果](extension_reports/2026-10-17/README_ZH.md)。7B两组固定条件复测、1.5B整句翻译及模长／方向恢复共1,620条条件记录，数值／设计核查通过。7B未跑全层网格；局部恢复效果取决于位置，未证明稳定质量提升。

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

## 扩展执行入口

新批次与首轮分开保存。完成状态和原始证据见[批次目录](runs/README_ZH.md)：7B固定条件复验、整句翻译迁移、模长／方向恢复。两组条件取自此前1.5B探索；沿用已暴露的合成样本，不作为新的独立测试集。

| 直接文件 | 用途 |
|---|---|
| [streaming_cpu.py](streaming_cpu.py) | 大权重保留原BF16存储，每次运算转FP32；1.5B与常规FP32加载等价对照，7B单独核查数值门槛 |
| [restoration.py](restoration.py) | 预填充时在一个block输出位置恢复模长、方向或完整向量 |
| [extension_support.py](extension_support.py) | 冻结清单、逐条持久化和运行清单 |
| [prepare_extensions.py](prepare_extensions.py) | 独立冻结批次，整句任务重新定位token |
| [run_extensions.py](run_extensions.py) | 任务形式门槛、原数值门槛及固定条件执行 |
| [audit_extensions.py](audit_extensions.py) | 独立核对设计、分词、首token向量、缓存和恢复几何 |
| [analyze_extensions.py](analyze_extensions.py) | 描述性统计、图表和输出审核导出 |
| [validate_loader.py](validate_loader.py) | 真实模型的FP32加载方式等价对照 |
| [test_extensions.py](test_extensions.py) | 六项几何、运算等价与hook生命周期控制 |
| [replay_donors.py](replay_donors.py)、[prepare_donor_replay.py](prepare_donor_replay.py) | 全60条干净供体独立重放与父原始文件身份绑定 |
| [donor_replay_plan_20261017.json](donor_replay_plan_20261017.json) | 父恢复批次推理前提交的供体重放方案 |
| [extension_reports/](extension_reports/README_ZH.md) | 合并解读、补充数值核查、选例及可复算汇总 |
