# 自动分数和人工评价分别能说明什么

[English](README.md) | 中文 · [游戏翻译微调](../README_ZH.md) / `evaluation/`

<!-- directory-readme: v1 -->

同一条原文可能有多种正确译法。假如项目参考写“诺德人”，另一版写“诺德”，词面相似度会受影响。是否真的错译，要回到上下文判断。两种写法都出现在[项目用语表](../resources/shared-project-assets-20260922/prompt_suffix.txt)里。

## 三项指标分开看

| 指标 | 衡量什么 | 读表时留意什么 |
|---|---|---|
| COMET | 评分模型根据原文、译文和参考译文估计质量 | 0.86 不能读成 86% 的句子译对了。完整译文超出容量时，该系统整组均值留空。 |
| BLEU | 译文与参考译文中连续词段的重合程度 | 用 SacreBLEU 的 `zh` 分词计算整套语料的分数。按组重抽样时每次重算，不平均单句分数。 |
| chrF | 连续字符片段的重合程度 | 中文用词改变也会影响它。同一组参考译文中的错误可能同时影响三项指标。 |

[早期评测方案](../configs/evaluation.json)和[六系统、两种输入的设计](../configs/comparison_arms.json)保留了当初的要求。实际 [Seed44 训练](../configs/grpo_half_lr_seed44_20260927.json)用 MetricX 计算质量奖励，BLEU 同时参与了训练和评测。比较不同阶段时，先核对模型、题目和实际完成的轮次。

## 从评分追到原文

- [验证集 200 条](../reports/validation-2026-09-22-v2/README_ZH.md)参与了模型选择。它用来帮助开发，不能用来估计新题上的表现。
- [常规测试 300 条](../reports/independent-test300-20260927/README_ZH.md)有 23 个文本组。种子 42 和 43 在同一条原文上重复生成，[长度记录](../reports/independent-test300-20260927/full-text-capacity.json)解释了缺失值。
- [挑战测试 100 条](../reports/challenge100-20261012/README_ZH.md)有 40 个文本组。三个本地模型各翻一轮，DeepSeek 翻十轮，共 1,300 份译文。每一轮都翻同一批原文。解读差值区间时要考虑文本分组和重复轮次。

[人工盲评记录格式](human_review.schema.json)要求隐藏模型名，评审者可以选 A、B、打平或无法判断，并标注漏译、术语、格式等错误及严重程度。A 和 B 是匿名显示位置。仓库有字段定义和抽样记录，独立盲评尚未完成。
