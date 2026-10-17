# 2026-09-22_sft_rank16_01

[English](README.md) | 中文

<!-- directory-readme: v1 -->

已完成一轮SFT参数对照：rank16 / lr1e-5。1,006次更新、39,688个监督token、200条验证译文均已留档，随后完成COMET／BLEU／chrF评分。第1,006步为事前固定比较节点。248个adapter张量更新，新模型重载loss差0、greedy一致，基座哈希未变。

inputs/封存配置、数据顺序和运行环境；outputs/为原始验证损失、译文及完成时结果；logs/为逐步更新记录。原始结果中的待评分标记保留完成时状态，后续分数见独立报告。两任务在同一GPU并发，耗时不是串行性能基准。最终test未运行。

[评分与对照报告](../../reports/sft-ablation-2026-09-22/README_ZH.md)
