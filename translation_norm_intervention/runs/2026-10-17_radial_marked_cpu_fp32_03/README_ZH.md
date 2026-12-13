# 把要翻译的词标出来以后，模型选了什么？

[English](README.md) | [中文](README_ZH.md) · [七次运行](../README_ZH.md)

<!-- directory-readme: v1 -->

Qwen2.5-1.5B-Instruct 的 60 条原始回答都符合中文短答要求，但它也会把水果 *date* 译成「葡萄」。这次要问的是，保持句子不变，缩放源词所在位置的向量后，模型还会给出原来的答案吗？

先在 36 句中选择两种缩放方式，再用包含 *mouse*、*palm*、*date*、*club* 的另外 24 句检验。第 7 层乘 0.5 后有 **8/24** 条回答变化，第 3 层乘 2 后有 **7/24** 条变化。预设词形的命中数从 17 分别变为 20 和 15。近义表达也可能只命中其中一种写法。没有独立人工评分。

[逐句译文](analysis_v2/all-output-review.csv) · [四个例子的解读](analysis_v2/INTERPRETATION_ZH.md) · [统计与图表](analysis_v2/README_ZH.md) · [旧版图表](analysis_v1/README_ZH.md)

## 怎么核对这些数字

- [规则](frozen/protocol.json)、[例句与位置](frozen/cases.jsonl)和[提示修改记录](frozen/prompt-development-decision.json)说明样本怎样准备。[格式检查](taskability.json)只看回答形式，所有句子都保留。
- [选择记录](selection.json)给出两个条件。[原始输出](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/translation_norm_intervention/runs/2026-10-17_radial_marked_cpu_fp32_03/results.jsonl)（[文件页](results.jsonl)）有 1,782 条，包括 252 条明确复用基线的记录。模型共计算 5,243 次，使用 [CPU 上的 FP32 精度](runtime.json)。
- [19,609 项独立检查](independent-validation-v1.json)核对设计和数值。[银行例句](../../diagnostics/2026-10-17_marked_mechanism_vectors_01/README_ZH.md)展示各层的计算变化。[清单](run-manifest.json)保存文件校验值。第二版补充例句、统一图表配色，统计量沿用第一版。

[`traces/`](traces/) 保存了第 15 层缩放向量时的 12 份计算记录。
