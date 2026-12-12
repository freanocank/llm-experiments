# 抑制一批神经元，重复会停止吗？

[English](README.md) | 中文

<!-- directory-readme: v1 -->

指令版翻译 *craft* 时，有三条回答陷入循环。我们每次拿两条挑出前馈网络里活跃的神经元，在第三条里把它们的输出设为零。三条轮流做测试，每条分别试 128 个和 1,024 个神经元。

六次尝试中，只有一次改变了重复的措辞。每次观察 96 个词元，六次都没等到结束标记。另用聊天格式检查原有回答，36 次里有 26 次保持原样。

## 那一次偏离，到底写了什么？

留出没有示例的 *craft*，用其余两条记录筛选 1,024 个神经元。把这些神经元的输出设为零，模型继续原文 14 个词元后开始改变措辞。它先后写了「最终答案（简洁且符合要求）」和「最终答案（最简洁且符合要求）」，每次又写「制作 制作」。字面上有了变化，程序就不再把它判成完全相同的循环。人读起来仍在重复。[完整输出](REPORT.md)

| 留作测试的示例数 | 抑制 128 个后仍与原循环一致的词元 | 抑制 1,024 个后 | 两种规模下分别原样保留的聊天回答 |
|---|---:|---:|---|
| 0 | 96 | 14 | 5/6、4/6 |
| 1 | 96 | 96 | 5/6、4/6 |
| 8 | 96 | 96 | 4/6、4/6 |

96 表示观察结束时仍没有偏离。另用六个聊天输入检查普通回答有没有受影响，每次都重新让模型作答。有些「支持」变成了「支持位」或「支持英雄」。保留率衡量的是完整的词元序列能否复现，没有判断译文变好还是变差。

## 随机对照暴露了什么问题？

同层随机挑选同样多的神经元，把输出置零，18 次都没有偏离旧循环。另一组随机改变神经元的数值，力求让改变量和候选组一样大。18 次中有 8 次偏离，可是 17 次至少有一层、一个位置的相对误差超过 2%。对应的 108 次聊天检查也全部超过这一门槛。[精度复查](precision_audit/README_ZH.md)展示了一次具体的舍入误差。不能用这组数值断定哪种同等强度的干预更好。

## 数据和程序

**先看结果、解释和纳入总报告的段落**

[REPORT.md](REPORT.md) · [interpretation.md](interpretation.md) · [report_section.md](report_section.md)

**哪些随机对照偏离了预定幅度？**

[validation.json](validation.json) · [energy_control_failures.json](energy_control_failures.json) · [precision_audit/](precision_audit/README_ZH.md) · [precision_audit.log](precision_audit.log)

**对照计划、保存的输入和代码**

[PLAN.md](PLAN.md) · [frozen/](frozen/) · [code/](code/README_ZH.md)

**查含对照的 48 次循环干预和 288 次聊天检查**

[results/](results/README_ZH.md) · [loop_results.csv](loop_results.csv) · [chat_preservation.csv](chat_preservation.csv) · [aggregate_results.csv](aggregate_results.csv) · [derived_results.json](derived_results.json)

**追溯分析报错、后续运行和资源释放**

[analysis_initial_failure.log](analysis_initial_failure.log) · [analysis.log](analysis.log) · [control_test.log](control_test.log) · [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json)

[返回上一级](../README_ZH.md)
