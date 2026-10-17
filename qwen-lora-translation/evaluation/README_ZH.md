# 评测材料

[English](README.md) | 中文

<!-- directory-readme: v1 -->

指标设置在 [evaluation.json](../configs/evaluation.json)。原版／SFT／DeepSeek的200条验证集开发结果见[对照报告](../reports/validation-2026-09-22-v2/README_ZH.md)；正式test与独立人工评测未运行。

**[六系统×两种资料条件矩阵](../configs/comparison_arms.json)的每个条件都必须报告 COMET 和 BLEU：**千问原版、SFT、SFT＋GRPO（无／有多样性奖励）、直接 GRPO、DeepSeek V4.1 Flash，各自评测不提供／提供共享项目资料。BLEU 使用 [SacreBLEU](https://github.com/mjpost/sacrebleu) 的中文 `zh` 分词，正式评分前冻结实际安装版本及设置，并保存评分 signature。计算整套语料的 corpus BLEU，不对逐句 BLEU 求平均。所有条件使用相同的冻结测试 ID、参考译文和输出处理规则；常规测试与预先定义的挑战测试分别报告。

BLEU 衡量与参考译文的字面重合程度，不是翻译正确率。将它与 COMET、chrF、术语、占位符／标签检查及人工盲评并列解读，不把原始分数混成一个总分。BLEU 的配对区间需要在每次按组重采样后重新计算 corpus BLEU。依赖提案见 [requirements-eval.in](../env/requirements-eval.in)；评分运行器和独立环境已通过真实运行验证。

GRPO方案将使用COMET与BLEU作为训练奖励，当前GRPO尚未执行。它们仍是最终必报指标，但保留集分数上涨不能独立证明整体翻译质量改善；各组统一结合人工盲评与项目正确性检查。chrF 或另一种相关评分模型也不能替代人工证据。最终分别报告 COMET 与 corpus BLEU。主／次比较以矩阵为准，盲评中的随机 A/B 标签不等于矩阵系统编号。

- [human_review.schema.json](human_review.schema.json) — 一条已完成人工盲评记录的字段规范

[上一级](../README_ZH.md)
