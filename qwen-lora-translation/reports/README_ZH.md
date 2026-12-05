# 结果分析与文章材料

[English](README.md) | 中文

最新：[SFT参数结果](sft-ablation-2026-09-22/README_ZH.md)。rank16和较低学习率两组训练、各200条验证译文及评分均完成。先前的[纯SFT四轮结果](sft-epochs-2026-09-22/README_ZH.md)继续保留，按固定规则选择第1轮；Excel中追加参数矩阵、译文和图表，人工评价J列不变。

<!-- directory-readme: v1 -->

- [变量回放译文的分组复算](replay-structure-review-20261117/README_ZH.md) — 公众号用分析，对 500 条既有开发及回归译文逐句配对重算。

已保存数据处理、真实SFT以及200条三组验证集对照。当前自动指标结论仅限开发预览，实验设计在docs/。

- [intake-2026-09-21/](intake-2026-09-21/README_ZH.md) — ParaTranz 中文成品包内容盘点与分集方案
- [alignment-2026-09-21/](alignment-2026-09-21/README_ZH.md) — 配对阶段：本机英文与中文配对、候选数量和分集提案

- [curation-2026-09-22/](curation-2026-09-22/README_ZH.md) — 当前：批量标注、真实分集、字段用途与最终完整性检查

- [sft-2026-09-22-v2/](sft-2026-09-22-v2/README_ZH.md) — 已完成SFT的统计、损失与资源曲线；首版图表单独保留。

- [validation-2026-09-22-v2/](validation-2026-09-22-v2/README_ZH.md) — 当前三组COMET／BLEU／chrF、区间、全部200条样例及案例分析；v1保留。

[上一级](../README_ZH.md)

- [workbook-2026-09-22/](workbook-2026-09-22/README_ZH.md) — 可编辑Excel主表、人工评价列、纯SFT轮数矩阵与训练图表。

- [sft-ablation-2026-09-22/](sft-ablation-2026-09-22/README_ZH.md) — rank／学习率对照及并发资源记录。

- [grpo-queue-2026-09-22/](grpo-queue-2026-09-22/README_ZH.md) — 当前GRPO双任务执行队列。

- [shared-assets-preflight-20260922/](shared-assets-preflight-20260922/README_ZH.md) — 共享资料分词预检，无推理。

- [comet-capacity-20260922/](comet-capacity-20260922/README_ZH.md)
- [grpo-queue-2026-09-22-v4/](grpo-queue-2026-09-22-v4/README_ZH.md)

- [metricx-preflight-20260922/](metricx-preflight-20260922/README_ZH.md)

- [sft-factorial-20260922/](sft-factorial-20260922/README_ZH.md)

- [metricx-reward-gate-20260922](metricx-reward-gate-20260922/README_ZH.md)

- [metricx-queue-20260922](metricx-queue-20260922/README_ZH.md)

- [reserve-qe-20260922](reserve-qe-20260922/README_ZH.md)

- [sft-expansion-queue-20260923](sft-expansion-queue-20260923/README_ZH.md)

- [metricx-progress-20260923-001](metricx-progress-20260923-001/README_ZH.md)

- [metricx-progress-20260923-002](metricx-progress-20260923-002/README_ZH.md)

- [metricx-checkpoint-preview-20260923-c250](metricx-checkpoint-preview-20260923-c250/README_ZH.md)

- [metricx-checkpoint-preview-20260923-c500](metricx-checkpoint-preview-20260923-c500/README_ZH.md)

- [metricx-progress-20260923-003](metricx-progress-20260923-003/README_ZH.md)

- [metricx-checkpoint-preview-20260923-c750](metricx-checkpoint-preview-20260923-c750/README_ZH.md)

- [sft-expanded-progress-20260923-001](sft-expanded-progress-20260923-001/README_ZH.md)

- [sft-expanded-matched-control-preflight-20260923](sft-expanded-matched-control-preflight-20260923/README_ZH.md)

- [metricx-grpo-c-20260923](metricx-grpo-c-20260923/README_ZH.md)

- [metricx-checkpoint-preview-20260923-c1003](metricx-checkpoint-preview-20260923-c1003/README_ZH.md)

- [sft-expanded-expanded_fresh-20260923](sft-expanded-expanded_fresh-20260923/README_ZH.md)

- [sft-expanded-matched-control-fresh-20260923](sft-expanded-matched-control-fresh-20260923/README_ZH.md)

- [metricx-checkpoint-preview-20260923-d250](metricx-checkpoint-preview-20260923-d250/README_ZH.md)

- [metricx-progress-d-20260923-001](metricx-progress-d-20260923-001/README_ZH.md)

- [sft-expanded-continue-progress-20260923-001](sft-expanded-continue-progress-20260923-001/README_ZH.md)

- [sft-expanded-continue-progress-20260923-002](sft-expanded-continue-progress-20260923-002/README_ZH.md)

- [metricx-checkpoint-preview-20260923-d500](metricx-checkpoint-preview-20260923-d500/README_ZH.md)

- [metricx-progress-d-20260923-002](metricx-progress-d-20260923-002/README_ZH.md)

- [sft-expanded-continue-progress-20260923-003](sft-expanded-continue-progress-20260923-003/README_ZH.md)

- [sft-expanded-continue-progress-20260923-004](sft-expanded-continue-progress-20260923-004/README_ZH.md)

- [sft-expanded-continue-progress-20260923-005](sft-expanded-continue-progress-20260923-005/README_ZH.md)

- [metricx-checkpoint-preview-20260923-d750](metricx-checkpoint-preview-20260923-d750/README_ZH.md)

- [sft-expanded-expanded_continue-20260923](sft-expanded-expanded_continue-20260923/README_ZH.md)

- [sft-expanded-matched-control-both-20260923](sft-expanded-matched-control-both-20260923/README_ZH.md)

- [sft-expanded-lr2p5e6-queue-20260923](sft-expanded-lr2p5e6-queue-20260923/README_ZH.md)

- [sft-expanded-lr2p5e6-progress-20260923-001](sft-expanded-lr2p5e6-progress-20260923-001/README_ZH.md)

- [metricx-grpo-d-20260923](metricx-grpo-d-20260923/README_ZH.md)
