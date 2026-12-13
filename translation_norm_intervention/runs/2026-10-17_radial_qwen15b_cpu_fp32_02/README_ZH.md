# 程序跑完了，为什么还要重做？

[English](README.md) | [中文](README_ZH.md) · [七次运行](../README_ZH.md)

<!-- directory-readme: v1 -->

旧提示要求翻译「最后一个词」。模型在干预前就经常答错语言。**60 条回答中，有 42 条连一个汉字都没有。** 只有 12 条回答出现在预设中文词表中，其中验证组占 4 条（共 24 条）。要比较中文译词，得先让模型用中文回答。

这里的 [19,602 项检查](independent-validation-v1.json)核对的是 1,782 条记录里的计算过程。比如复用缓存和从头计算得到的分数是否一致。即使模型答的是英文，这一项也能通过。

- [看原始输出](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/translation_norm_intervention/runs/2026-10-17_radial_qwen15b_cpu_fp32_02/results.jsonl)（[文件页](results.jsonl)）和[任务复核](task-review-v2.json)，了解模型实际用了什么语言。
- [最初分析](analysis_v1/README_ZH.md)保留当时的统计。[第二版](analysis_v2/README_ZH.md)添加语言检查，修正图中文字，沿用原统计。
- [下一次实验](../2026-10-17_radial_marked_cpu_fp32_03/README_ZH.md)改用括号标出源词，也更换了验证词。因此不能把两次的差异全部归给提示。

在 [`frozen/`](frozen/) 里可以查[实验方案](frozen/protocol.json)和[例句](frozen/cases.jsonl)。[`traces/`](traces/) 保存了第 15 层缩放向量时的 12 份计算记录。
