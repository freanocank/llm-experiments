# 屏蔽少数注意力头，能打断原来的循环吗？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

在历史屏蔽实验开始后，研究者又设计了这组测试。先让模型读重复的随机序列，从 784 个注意力头中挑出最常指向上一轮后继位置的 8 个或 24 个。再换回四个真实循环，限制这些头读取重复历史。

八种候选组合里有两种偏离旧循环，同层随机选头的 24 种对照里没有。两条偏离的输出仍在重复。在没有示例的 craft 案例中，屏蔽前 8 个头后，原文只维持了 27 个词元。扩大到前 24 个头，反而维持了全部 48 个词元。[合并报告](../REPORT.md)还比较了其他历史位置。

## 两次偏离分别出现在什么地方？

先看[所有层的实验](../runs/README_ZH.md)。这里沿用同样的计数，在最多 48 个新词元里，数一数开头有多少还与原文完全一样。每种候选组合都另选三组同层、同数量的随机头做比较。

| 题目 | 示例数 | 屏蔽前 8 个候选头 | 屏蔽前 24 个候选头 | 六个随机对照 |
|---|---:|---:|---:|---|
| craft | 0 | 27 | 48 | 全部 48 |
| craft | 1 | 48 | 24 | 全部 48 |
| craft | 8 | 48 | 48 | 全部 48 |
| support | 0 | 48 | 48 | 全部 48 |

还有一次范围更小的测试。仍然选前 24 个头，但每轮只屏蔽下一个词元在之前各轮出现的位置。四个案例和 12 个其他位置对照都照旧写了 48 个词元。连同 8 次没有实际屏蔽的校准，合计 56 次，都未生成结束标记。随机序列上的表现不足以确定哪些头对四个自然循环都不可缺少。

## 查回原始材料

**候选名单、与随机头的比较及屏蔽位置的比较**

[selected_heads.csv](selected_heads.csv) · [head_comparisons.csv](head_comparisons.csv) · [phase_comparisons.csv](phase_comparisons.csv)

**逐次结果与汇总**

[trial_results.csv](trial_results.csv) · [derived_results.json](derived_results.json)

**查追加方案、保存的材料和程序**

[PLAN.md](PLAN.md) · [frozen/](frozen/) · [code/](code/README_ZH.md)

**核对输入、执行与检查结果**

[runs/](runs/README_ZH.md) · [run.log](run.log) · [analysis.log](analysis.log) · [validation.json](validation.json) · [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json)

**了解第一次启动为何没有生成输出**

[startup_failed_path_check/](startup_failed_path_check/README_ZH.md)

[返回研究总览](../../README_ZH.md)
