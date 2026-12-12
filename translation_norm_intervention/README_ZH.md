# 把一个向量放大一倍，译文会变吗？

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

英文原句是 *The sweet brown fruit sold at the market was a date.* 让 Qwen2.5-1.5B-Instruct 翻译整句，模型先答「市场上的甜棕色水果是**枣**。」保持英文和提示不变，只在模型处理 *date* 时把一个向量乘以 2，译文变成「市场上的甜棕色水果是**苹果**。」[查看这条例句及其他对照](extension_reports/2026-10-17/selected-case-review.csv)

模型逐层处理每个输入位置。层与层之间传递的那串数叫残差向量。实验只在指定层处理一个位置前，把整串数乘以同一个正数。此刻向量的方向不变，长度变了。后续计算仍可能让它转向。

## 同样的操作，换个任务会怎样？

表中数字表示与同一个模型未干预时相比，24 句里有多少句输出文字不同。层号从 0 开始。整句里改一个字也算一次变化。

| 只缩放目标词 | 第 7 层乘 0.5 | 第 3 层乘 2 | 读结果时要留意 |
|---|---:|---:|---|
| [1.5B 只翻标出的词](runs/2026-10-17_radial_marked_cpu_fp32_03/README_ZH.md) | 8/24 | 7/24 | 用另外 36 句选定这两种操作后，才测这 24 句。 |
| [7B 只翻标出的词](runs/2026-10-17_7b_fixed_transfer_01/README_ZH.md) | 1/24 | 1/24 | 两次都改了 palm 的说法，仍指同一词义。 |
| [1.5B 翻整句](runs/2026-10-17_sentence_transfer_01/README_ZH.md) | 14/24 | 11/24 | 有同义改写，也有把枣译成苹果这样的错误。 |

后两行复用首行的句子。整句比单词有更多地方可以改，不能按变化次数给模型排好坏。三项后续实验均未做独立人工盲评。

## 从结果回到原始记录

- [恢复原来的向量](runs/2026-10-17_geometry_restoration_01/README_ZH.md)时，模型能回到原答案。只让它翻 *date* 时，原答案恰好是错的「葡萄」。[三项后续实验详解](extension_reports/README_ZH.md)比较了在不同位置恢复向量的效果。
- [七次运行](runs/README_ZH.md)记录了正式实验，也保留了中断、数值检查失败、模型用错语言的尝试。[十二项排查](diagnostics/README_ZH.md)说明为什么后来改了提示和计算方式。
- [附件索引](../.project/artifacts/local-artifacts.json)登记只保存在本地的大数组。公开的逐句输出和统计表可以直接阅读。

<details>
<summary>按实验步骤找脚本和输入文件</summary>

| 文件 | 用途 |
| --- | --- |
| [experiment_spec.md](experiment_spec.md) | 原定问题、判断规则，以及何时必须停止 |
| [starter_cases.jsonl](starter_cases.jsonl) · [fresh_validation_groups.json](fresh_validation_groups.json) | 最初六个样例和后来单独选出的 24 个验证句 |
| [prepare_run.py](prepare_run.py) · [prepare_marked_run.py](prepare_marked_run.py) · [case_alignment.py](case_alignment.py) | 分组、标记源词，核对它在分词后的位置 |
| [prompt_taskability.py](prompt_taskability.py) · [test_taskability_gate.py](test_taskability_gate.py) | 检查模型是否按要求用中文简短作答 |
| [radial_intervention.py](radial_intervention.py) · [model_ops.py](model_ops.py) · [trace_ops.py](trace_ops.py) | 缩放向量，给候选译词打分，记录各层的计算结果 |
| [run_experiment.py](run_experiment.py) · [diagnose_cache.py](diagnose_cache.py) | 执行初试，用完整重算检查缓存能否复用 |
| [capture_mechanism.py](capture_mechanism.py) | 记录固定例句中各层的向量与注意力缓存 |
| [validate_run.py](validate_run.py) · [analyze_run.py](analyze_run.py) · [plot_run.py](plot_run.py) | 用保存的结果检查数值、计算配对差异和绘图 |
| [test_radial_intervention.py](test_radial_intervention.py) · [test_run_persistence.py](test_run_persistence.py) | 检查缩放位置、执行次数和中断后的记录 |
| [streaming_cpu.py](streaming_cpu.py) · [validate_loader.py](validate_loader.py) | 比较两种加载权重的方法，检查节省内存会不会改变输出 |
| [prepare_extensions.py](prepare_extensions.py) · [run_extensions.py](run_extensions.py) · [extension_support.py](extension_support.py) | 准备并执行三项后续实验，保存配置和每条输出 |
| [restoration.py](restoration.py) · [test_extensions.py](test_extensions.py) | 分别恢复向量长度、方向或两者，并测试替换范围 |
| [prepare_donor_replay.py](prepare_donor_replay.py) · [replay_donors.py](replay_donors.py) · [donor_replay_plan_20261017.json](donor_replay_plan_20261017.json) | 按事先写下的方案重算未干预的向量，核对恢复时用的值 |
| [audit_extensions.py](audit_extensions.py) · [analyze_extensions.py](analyze_extensions.py) | 核查分词位置和数值，生成统计表、逐句对照和图 |

</details>
