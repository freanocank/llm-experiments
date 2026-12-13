# 按研究问题查实验结果

[English](README.md) | 中文 · [游戏翻译微调](../README_ZH.md) / `reports/`

<!-- directory-readme: v1 -->

**同一版 Seed44，换一批题，排名就变了。** 在[常规 300 条](independent-test300-20260927/README_ZH.md)上三项自动得分都低于 DeepSeek 十轮均值，在[挑战 100 条](challenge100-20261012/README_ZH.md)上都更高。下表还列出另外两种训练对照。

## 四次比较，四组结果

| 比较 | 主要结果 | 原始记录 |
|---|---|---|
| 首轮训练，200 条验证题 | 千问 COMET 从 0.8168 升到 0.8294。这 200 条也用于挑选模型。 | [训练曲线](sft-2026-09-22-v2/README_ZH.md)和[三组验证结果](validation-2026-09-22-v2/README_ZH.md) |
| 更换种子，300 条常规题 | 种子 42 和 43 各有一条超长译文，无法计算三种子平均 COMET。Seed44 的三项分数低于 DeepSeek 十轮均值。 | [常规测试](independent-test300-20260927/README_ZH.md)和[完整译文长度](independent-test300-20260927/full-text-capacity.json) |
| 固定 Seed44，100 条挑战题 | Seed44 的三项分数均高于 DeepSeek 十轮均值。1,300 份译文完成了自动评分，独立人工盲评待做。 | [挑战结果](challenge100-20261012/README_ZH.md)、[评分复核](challenge100-queue-20261012/metrics-independent-audit.json)和[参考译文的局限](challenge100-validity-review-20261012/coverage-scorecard.md) |
| 再学 61 对偏好样本 | 修正部分训练样本的错误后，开发集和已看过的常规测试整体退步。新旧两版 LoRA 参数各取一半后，分数仍低于原来的 Seed44。 | [偏好训练](seed44-semantic-queue-20261014/closure.json)和[参数平均](seed44-half-mix-queue-20261014/closure.json) |

[11 月格式复核](replay-structure-review-20261117/README_ZH.md)比较了两种训练方法。一版专门多练带复杂变量的句子，另一版随机抽取练习材料。各查 500 条旧译文，两版都标出 6 条值得复查的格式问题，其中 4 条重合。

在[备用译文筛查](reserve-qe-20260922/README_ZH.md)中，程序给 9,255 条译文评分。第一轮选取 5,457 条，连同原有 1,006 条，共有 6,463 条。后来又补入 465 条。筛查分数只用于挑选要看的材料。[两次扩充的记录](../data/prepared/README_ZH.md)说明每次加了什么。

## 在本目录核对两套题的分数

用 Python 3 打开下面两份汇总，程序会按指标打印 Seed44 分数和十轮 DeepSeek 的算术平均。十轮翻译共用同一批原文。

```python
import json
from pathlib import Path
from statistics import mean

for folder, model in [
    ("independent-test300-20260927", "G_seed44"),
    ("challenge100-20261012", "seed44"),
]:
    scores = json.loads((Path(folder) / "summary.json").read_text())["metrics"]
    for metric, systems in scores.items():
        ds = mean(systems[f"DS_{i:02d}"] for i in range(1, 11))
        print(folder, metric, model, round(systems[model], 5), "DeepSeek", round(ds, 5))
```

常规测试的 COMET 应为 0.83346 和 0.84591，挑战集应为 0.86487 和 0.84801。这段代码只核对公开的汇总值，不重新给译文打分。

## 按用途查找

<details>
<summary>100 条挑战题及评分复核 (4)</summary>

- [challenge100-20261012](challenge100-20261012/README_ZH.md)
- [challenge100-format-ablation-20261012](challenge100-format-ablation-20261012/)
- [challenge100-queue-20261012](challenge100-queue-20261012/)
- [challenge100-validity-review-20261012](challenge100-validity-review-20261012/)

</details>

<details>
<summary>300 条常规测试和独立核对 (2)</summary>

- [independent-test300-20260927](independent-test300-20260927/README_ZH.md)
- [independent-test300-queue-20260927](independent-test300-queue-20260927/README_ZH.md)

</details>

<details>
<summary>不同随机种子和 Seed44 的后续试验 (10)</summary>

- [grpo-half-lr-seed43-20260927](grpo-half-lr-seed43-20260927/)
- [grpo-half-lr-seed43-progress-20260927-final](grpo-half-lr-seed43-progress-20260927-final/)
- [grpo-half-lr-seed44-20260927](grpo-half-lr-seed44-20260927/)
- [grpo-half-lr-seed44-progress-20260927-final](grpo-half-lr-seed44-progress-20260927-final/)
- [grpo-seed-replication-archive-20260927](grpo-seed-replication-archive-20260927/)
- [handoff-seed44-20261010](handoff-seed44-20261010/)
- [seed44-half-mix-20261014](seed44-half-mix-20261014/)
- [seed44-half-mix-queue-20261014](seed44-half-mix-queue-20261014/)
- [seed44-semantic-20261014](seed44-semantic-20261014/)
- [seed44-semantic-queue-20261014](seed44-semantic-queue-20261014/)

</details>

<details>
<summary>术语、变量回放和片段权重 (14)</summary>

- [independent-replay-20261004](independent-replay-20261004/README_ZH.md)
- [independent-replay-queue-20261004](independent-replay-queue-20261004/README_ZH.md)
- [literal-weight-20260928](literal-weight-20260928/README_ZH.md)
- [literal-weight-queue-20260928](literal-weight-queue-20260928/)
- [literal-weight-queue-20260928-v2](literal-weight-queue-20260928-v2/README_ZH.md)
- [replay-data-diagnosis-20260927](replay-data-diagnosis-20260927/)
- [replay-dose-20260928-v2](replay-dose-20260928-v2/)
- [replay-dose-queue-20260928](replay-dose-queue-20260928/README_ZH.md)
- [replay-dose-queue-20260928-v2](replay-dose-queue-20260928-v2/README_ZH.md)
- [replay-lr-20260928](replay-lr-20260928/)
- [replay-lr-queue-20260928](replay-lr-queue-20260928/README_ZH.md)
- [replay-pilot-20260927](replay-pilot-20260927/)
- [replay-pilot-queue-20260927](replay-pilot-queue-20260927/README_ZH.md)
- [replay-structure-review-20261117](replay-structure-review-20261117/README_ZH.md)

</details>

<details>
<summary>错误片段、生成前文与计算精度 (32)</summary>

- [error-span-anchor-20261009](error-span-anchor-20261009/)
- [error-span-anchor-greedy-diagnostic-20261009](error-span-anchor-greedy-diagnostic-20261009/)
- [error-span-anchor-queue-20261009](error-span-anchor-queue-20261009/README_ZH.md)
- [error-span-diagnostic-20261009](error-span-diagnostic-20261009/)
- [error-token-ul-centered-v4-20261009](error-token-ul-centered-v4-20261009/)
- [error-token-ul-cpu64-v5-20261009](error-token-ul-cpu64-v5-20261009/)
- [error-token-ul-cpu64-v6-20261009](error-token-ul-cpu64-v6-20261009/)
- [error-token-ul-cpu64-v7-20261009](error-token-ul-cpu64-v7-20261009/)
- [error-token-ul-cpu64-v8-20261009](error-token-ul-cpu64-v8-20261009/)
- [error-token-ul-cpu64-v9-20261009](error-token-ul-cpu64-v9-20261009/)
- [error-token-ul-greedy-diagnostic-v2-20261009](error-token-ul-greedy-diagnostic-v2-20261009/)
- [error-token-ul-greedy-diagnostic-v9-20261009](error-token-ul-greedy-diagnostic-v9-20261009/)
- [error-token-ul-numerics-v3-20261009](error-token-ul-numerics-v3-20261009/)
- [error-token-ul-queue-20261009](error-token-ul-queue-20261009/)
- [error-token-ul-v2-queue-20261009](error-token-ul-v2-queue-20261009/)
- [error-token-ul-v9-20261009](error-token-ul-v9-20261009/)
- [error-token-ul-v9-queue-20261009](error-token-ul-v9-queue-20261009/README_ZH.md)
- [final-relation-greedy-20261009](final-relation-greedy-20261009/)
- [final-relation-sft-20261009](final-relation-sft-20261009/)
- [final-relation-sft-evaluation-v2-20261009](final-relation-sft-evaluation-v2-20261009/README_ZH.md)
- [final-relation-sft-queue-20261009](final-relation-sft-queue-20261009/)
- [generation-precision-path-20261009](generation-precision-path-20261009/)
- [greedy-prefix-branch-diagnostic-20261009](greedy-prefix-branch-diagnostic-20261009/)
- [precision-free-generation-20261009](precision-free-generation-20261009/)
- [relation-family-coverage-20261009](relation-family-coverage-20261009/)
- [ul-context-refresh-20261009](ul-context-refresh-20261009/)
- [ul-context-refresh-greedy-diagnostic-20261009](ul-context-refresh-greedy-diagnostic-20261009/)
- [ul-context-refresh-queue-20261009](ul-context-refresh-queue-20261009/README_ZH.md)
- [ul-gradient-contribution-20261009](ul-gradient-contribution-20261009/)
- [ul-gradient-contribution-v2-20261009](ul-gradient-contribution-v2-20261009/README_ZH.md)
- [ul-gradient-contribution-v3-20261009](ul-gradient-contribution-v3-20261009/README_ZH.md)
- [ul-prefix-coverage-20261009](ul-prefix-coverage-20261009/)

</details>

<details>
<summary>偏好训练、真实错误和样本覆盖 (37)</summary>

- [coverage-accum-20261003](coverage-accum-20261003/README_ZH.md)
- [coverage-accum-queue-20261003](coverage-accum-queue-20261003/README_ZH.md)
- [coverage-dpo-20261003-v2](coverage-dpo-20261003-v2/README_ZH.md)
- [coverage-dpo-queue-20261003](coverage-dpo-queue-20261003/README_ZH.md)
- [coverage-dpo-queue-20261003-v2](coverage-dpo-queue-20261003-v2/README_ZH.md)
- [coverage-preference-mining-20261003](coverage-preference-mining-20261003/)
- [deployment-error-dpo-20261008](deployment-error-dpo-20261008/README_ZH.md)
- [deployment-error-greedy-diagnostic-20261008](deployment-error-greedy-diagnostic-20261008/README_ZH.md)
- [deployment-error-greedy-diagnostic-v2-20261008](deployment-error-greedy-diagnostic-v2-20261008/README_ZH.md)
- [deployment-error-mining-20261008](deployment-error-mining-20261008/)
- [deployment-error-mining-round2-20261008](deployment-error-mining-round2-20261008/)
- [deployment-error-queue-20261008](deployment-error-queue-20261008/README_ZH.md)
- [deployment-priority-20261009](deployment-priority-20261009/)
- [deployment-priority-greedy-diagnostic-20261009](deployment-priority-greedy-diagnostic-20261009/)
- [deployment-priority-queue-20261009](deployment-priority-queue-20261009/README_ZH.md)
- [deployment-round2-greedy-diagnostic-v2-20261008](deployment-round2-greedy-diagnostic-v2-20261008/)
- [deployment-round2-preparation-20261008](deployment-round2-preparation-20261008/)
- [deployment-round2-v2-20261008](deployment-round2-v2-20261008/)
- [deployment-round2-v2-queue-20261008](deployment-round2-v2-queue-20261008/README_ZH.md)
- [deployment-sft-20261008](deployment-sft-20261008/)
- [deployment-sft-greedy-diagnostic-20261008](deployment-sft-greedy-diagnostic-20261008/)
- [deployment-sft-queue-20261008](deployment-sft-queue-20261008/README_ZH.md)
- [dpo-retention-20260929-v2](dpo-retention-20260929-v2/)
- [dpo-retention-queue-20260929](dpo-retention-queue-20260929/README_ZH.md)
- [dpo-retention-queue-20260929-v2](dpo-retention-queue-20260929-v2/README_ZH.md)
- [error-coverage-20261004](error-coverage-20261004/README_ZH.md)
- [error-coverage-low-lr-20261006](error-coverage-low-lr-20261006/README_ZH.md)
- [error-coverage-low-lr-queue-20261006](error-coverage-low-lr-queue-20261006/README_ZH.md)
- [error-coverage-queue-20261004](error-coverage-queue-20261004/README_ZH.md)
- [negative-refresh-greedy-diagnostic-20261008](negative-refresh-greedy-diagnostic-20261008/)
- [negative-refresh-queue-20261008](negative-refresh-queue-20261008/)
- [negative-refresh-v2-20261008](negative-refresh-v2-20261008/)
- [negative-refresh-v2-queue-20261008](negative-refresh-v2-queue-20261008/README_ZH.md)
- [semantic-dpo-20260928-v2](semantic-dpo-20260928-v2/README_ZH.md)
- [semantic-dpo-queue-20260928](semantic-dpo-queue-20260928/README_ZH.md)
- [semantic-dpo-queue-20260928-v2](semantic-dpo-queue-20260928-v2/README_ZH.md)
- [semantic-preference-mining-20260928](semantic-preference-mining-20260928/)

</details>

<details>
<summary>GRPO、奖励函数和评分模型 (38)</summary>

- [comet-capacity-20260922](comet-capacity-20260922/README_ZH.md)
- [completed-g-low-sft-archive-20260924](completed-g-low-sft-archive-20260924/)
- [grpo-half-lr-replication-queue-20260927](grpo-half-lr-replication-queue-20260927/README_ZH.md)
- [grpo-low-lr-archive-20260927](grpo-low-lr-archive-20260927/)
- [grpo-low-lr-queue-20260924](grpo-low-lr-queue-20260924/README_ZH.md)
- [grpo-low-lr-queue-20260924-v2](grpo-low-lr-queue-20260924-v2/README_ZH.md)
- [grpo-low-lr-review-20260927](grpo-low-lr-review-20260927/)
- [grpo-queue-2026-09-22](grpo-queue-2026-09-22/README_ZH.md)
- [grpo-queue-2026-09-22-v4](grpo-queue-2026-09-22-v4/README_ZH.md)
- [metricx-checkpoint-preview-20260923-c1003](metricx-checkpoint-preview-20260923-c1003/README_ZH.md)
- [metricx-checkpoint-preview-20260923-c250](metricx-checkpoint-preview-20260923-c250/README_ZH.md)
- [metricx-checkpoint-preview-20260923-c500](metricx-checkpoint-preview-20260923-c500/README_ZH.md)
- [metricx-checkpoint-preview-20260923-c750](metricx-checkpoint-preview-20260923-c750/README_ZH.md)
- [metricx-checkpoint-preview-20260923-d250](metricx-checkpoint-preview-20260923-d250/README_ZH.md)
- [metricx-checkpoint-preview-20260923-d500](metricx-checkpoint-preview-20260923-d500/README_ZH.md)
- [metricx-checkpoint-preview-20260923-d750](metricx-checkpoint-preview-20260923-d750/README_ZH.md)
- [metricx-checkpoint-preview-20260923-f250](metricx-checkpoint-preview-20260923-f250/README_ZH.md)
- [metricx-checkpoint-preview-20260923-f500](metricx-checkpoint-preview-20260923-f500/README_ZH.md)
- [metricx-checkpoint-preview-20260923-f750](metricx-checkpoint-preview-20260923-f750/README_ZH.md)
- [metricx-grpo-c-20260923](metricx-grpo-c-20260923/README_ZH.md)
- [metricx-grpo-d-20260923](metricx-grpo-d-20260923/README_ZH.md)
- [metricx-grpo-f-20260923](metricx-grpo-f-20260923/README_ZH.md)
- [metricx-preflight-20260922](metricx-preflight-20260922/README_ZH.md)
- [metricx-progress-20260923-001](metricx-progress-20260923-001/README_ZH.md)
- [metricx-progress-20260923-002](metricx-progress-20260923-002/README_ZH.md)
- [metricx-progress-20260923-003](metricx-progress-20260923-003/README_ZH.md)
- [metricx-progress-d-20260923-001](metricx-progress-d-20260923-001/README_ZH.md)
- [metricx-progress-d-20260923-002](metricx-progress-d-20260923-002/README_ZH.md)
- [metricx-progress-f-20260923-001](metricx-progress-f-20260923-001/README_ZH.md)
- [metricx-progress-f-20260923-final](metricx-progress-f-20260923-final/README_ZH.md)
- [metricx-queue-20260922](metricx-queue-20260922/README_ZH.md)
- [metricx-reward-gate-20260922](metricx-reward-gate-20260922/README_ZH.md)
- [strong-sft-grpo-g-20260924](strong-sft-grpo-g-20260924/)
- [strong-sft-grpo-g-progress-20260924-final](strong-sft-grpo-g-progress-20260924-final/)
- [strong-sft-grpo-low-lr-20260924](strong-sft-grpo-low-lr-20260924/)
- [strong-sft-grpo-low-lr-progress-20260924-final](strong-sft-grpo-low-lr-progress-20260924-final/)
- [strong-sft-grpo-queue-20260924](strong-sft-grpo-queue-20260924/README_ZH.md)
- [strong-sft-grpo-recovery-20260924](strong-sft-grpo-recovery-20260924/README_ZH.md)

</details>

<details>
<summary>监督微调、数据扩充和参数对照 (90)</summary>

- [depth32-repeat-gap-20260923](depth32-repeat-gap-20260923/README_ZH.md)
- [sft-2026-09-22](sft-2026-09-22/README_ZH.md)
- [sft-2026-09-22-v2](sft-2026-09-22-v2/README_ZH.md)
- [sft-ablation-2026-09-22](sft-ablation-2026-09-22/README_ZH.md)
- [sft-epochs-2026-09-22](sft-epochs-2026-09-22/README_ZH.md)
- [sft-expanded-continue-progress-20260923-001](sft-expanded-continue-progress-20260923-001/README_ZH.md)
- [sft-expanded-continue-progress-20260923-002](sft-expanded-continue-progress-20260923-002/README_ZH.md)
- [sft-expanded-continue-progress-20260923-003](sft-expanded-continue-progress-20260923-003/README_ZH.md)
- [sft-expanded-continue-progress-20260923-004](sft-expanded-continue-progress-20260923-004/README_ZH.md)
- [sft-expanded-continue-progress-20260923-005](sft-expanded-continue-progress-20260923-005/README_ZH.md)
- [sft-expanded-depth32-lore-ui-progress-20260923-001](sft-expanded-depth32-lore-ui-progress-20260923-001/README_ZH.md)
- [sft-expanded-depth32-lore-ui-progress-20260923-002](sft-expanded-depth32-lore-ui-progress-20260923-002/README_ZH.md)
- [sft-expanded-depth32-lore-ui-progress-20260923-003](sft-expanded-depth32-lore-ui-progress-20260923-003/README_ZH.md)
- [sft-expanded-depth32-lore-ui-progress-20260923-final](sft-expanded-depth32-lore-ui-progress-20260923-final/README_ZH.md)
- [sft-expanded-depth32-lore-ui-queue-20260923](sft-expanded-depth32-lore-ui-queue-20260923/)
- [sft-expanded-depth32-lore-ui-rank16-progress-20260923-001](sft-expanded-depth32-lore-ui-rank16-progress-20260923-001/README_ZH.md)
- [sft-expanded-depth32-lore-ui-rank16-progress-20260923-002](sft-expanded-depth32-lore-ui-rank16-progress-20260923-002/README_ZH.md)
- [sft-expanded-depth32-lore-ui-rank16-queue-20260923](sft-expanded-depth32-lore-ui-rank16-queue-20260923/)
- [sft-expanded-depth32-lore-ui-vs-v1-20260923](sft-expanded-depth32-lore-ui-vs-v1-20260923/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-001](sft-expanded-depth32-progress-20260923-001/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-002](sft-expanded-depth32-progress-20260923-002/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-003](sft-expanded-depth32-progress-20260923-003/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-004](sft-expanded-depth32-progress-20260923-004/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-005](sft-expanded-depth32-progress-20260923-005/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-006](sft-expanded-depth32-progress-20260923-006/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-final](sft-expanded-depth32-progress-20260923-final/README_ZH.md)
- [sft-expanded-depth32-queue-20260923](sft-expanded-depth32-queue-20260923/)
- [sft-expanded-depth32-queue-20260923-attempt02](sft-expanded-depth32-queue-20260923-attempt02/)
- [sft-expanded-depth32-rank16-progress-20260923-001](sft-expanded-depth32-rank16-progress-20260923-001/README_ZH.md)
- [sft-expanded-depth32-rank16-progress-20260923-002](sft-expanded-depth32-rank16-progress-20260923-002/README_ZH.md)
- [sft-expanded-depth32-rank16-progress-20260923-003](sft-expanded-depth32-rank16-progress-20260923-003/README_ZH.md)
- [sft-expanded-depth32-rank16-progress-20260923-004](sft-expanded-depth32-rank16-progress-20260923-004/README_ZH.md)
- [sft-expanded-depth32-rank16-progress-20260923-final](sft-expanded-depth32-rank16-progress-20260923-final/)
- [sft-expanded-depth32-rank16-queue-20260923](sft-expanded-depth32-rank16-queue-20260923/)
- [sft-expanded-depth32-rank16-queue-20260923-attempt02](sft-expanded-depth32-rank16-queue-20260923-attempt02/)
- [sft-expanded-depth32-rank16-vs-rank8-20260923](sft-expanded-depth32-rank16-vs-rank8-20260923/README_ZH.md)
- [sft-expanded-depth32-vs-fresh-20260923](sft-expanded-depth32-vs-fresh-20260923/README_ZH.md)
- [sft-expanded-expanded_continue-20260923](sft-expanded-expanded_continue-20260923/README_ZH.md)
- [sft-expanded-expanded_depth32-20260923](sft-expanded-expanded_depth32-20260923/README_ZH.md)
- [sft-expanded-expanded_depth32_lore_ui-20260923](sft-expanded-expanded_depth32_lore_ui-20260923/README_ZH.md)
- [sft-expanded-expanded_depth32_rank16-20260923](sft-expanded-expanded_depth32_rank16-20260923/README_ZH.md)
- [sft-expanded-expanded_fresh-20260923](sft-expanded-expanded_fresh-20260923/README_ZH.md)
- [sft-expanded-expanded_lr1e5-20260923](sft-expanded-expanded_lr1e5-20260923/README_ZH.md)
- [sft-expanded-expanded_lr2p5e6-20260923](sft-expanded-expanded_lr2p5e6-20260923/README_ZH.md)
- [sft-expanded-expanded_rank16-20260923](sft-expanded-expanded_rank16-20260923/README_ZH.md)
- [sft-expanded-lr1e5-progress-20260923-001](sft-expanded-lr1e5-progress-20260923-001/README_ZH.md)
- [sft-expanded-lr1e5-progress-20260923-002](sft-expanded-lr1e5-progress-20260923-002/README_ZH.md)
- [sft-expanded-lr1e5-progress-20260923-final](sft-expanded-lr1e5-progress-20260923-final/)
- [sft-expanded-lr1e5-progress-20260923-final-v2](sft-expanded-lr1e5-progress-20260923-final-v2/README_ZH.md)
- [sft-expanded-lr1e5-queue-20260923](sft-expanded-lr1e5-queue-20260923/)
- [sft-expanded-lr1e5-queue-20260923-attempt02](sft-expanded-lr1e5-queue-20260923-attempt02/)
- [sft-expanded-lr1e5-vs-fresh-20260923](sft-expanded-lr1e5-vs-fresh-20260923/README_ZH.md)
- [sft-expanded-lr2p5e6-progress-20260923-001](sft-expanded-lr2p5e6-progress-20260923-001/README_ZH.md)
- [sft-expanded-lr2p5e6-progress-20260923-002](sft-expanded-lr2p5e6-progress-20260923-002/README_ZH.md)
- [sft-expanded-lr2p5e6-progress-20260923-003](sft-expanded-lr2p5e6-progress-20260923-003/README_ZH.md)
- [sft-expanded-lr2p5e6-progress-20260923-004](sft-expanded-lr2p5e6-progress-20260923-004/README_ZH.md)
- [sft-expanded-lr2p5e6-progress-20260923-005](sft-expanded-lr2p5e6-progress-20260923-005/README_ZH.md)
- [sft-expanded-lr2p5e6-queue-20260923](sft-expanded-lr2p5e6-queue-20260923/README_ZH.md)
- [sft-expanded-lr2p5e6-vs-fresh-20260923](sft-expanded-lr2p5e6-vs-fresh-20260923/README_ZH.md)
- [sft-expanded-matched-control-both-20260923](sft-expanded-matched-control-both-20260923/README_ZH.md)
- [sft-expanded-matched-control-fresh-20260923](sft-expanded-matched-control-fresh-20260923/README_ZH.md)
- [sft-expanded-matched-control-preflight-20260923](sft-expanded-matched-control-preflight-20260923/README_ZH.md)
- [sft-expanded-progress-20260923-001](sft-expanded-progress-20260923-001/README_ZH.md)
- [sft-expanded-rank16-progress-20260923-001](sft-expanded-rank16-progress-20260923-001/README_ZH.md)
- [sft-expanded-rank16-progress-20260923-002](sft-expanded-rank16-progress-20260923-002/README_ZH.md)
- [sft-expanded-rank16-progress-20260923-final](sft-expanded-rank16-progress-20260923-final/README_ZH.md)
- [sft-expanded-rank16-queue-20260923](sft-expanded-rank16-queue-20260923/)
- [sft-expanded-rank16-queue-20260923-attempt02](sft-expanded-rank16-queue-20260923-attempt02/)
- [sft-expanded-rank16-vs-fresh-20260923](sft-expanded-rank16-vs-fresh-20260923/README_ZH.md)
- [sft-expansion-capacity-20260923](sft-expansion-capacity-20260923/README_ZH.md)
- [sft-expansion-queue-20260923](sft-expansion-queue-20260923/README_ZH.md)
- [sft-factorial-20260922](sft-factorial-20260922/README_ZH.md)
- [sft-luna-selection-20260923](sft-luna-selection-20260923/)
- [sft-luna-selection-queue-20260923](sft-luna-selection-queue-20260923/)
- [sft-v2-low-lr-20260924](sft-v2-low-lr-20260924/README_ZH.md)
- [sft-v2-low-lr-progress-20260924-final](sft-v2-low-lr-progress-20260924-final/)
- [sft-v2-low-lr-queue-20260924](sft-v2-low-lr-queue-20260924/README_ZH.md)
- [sft-v2-next-stage-queue-20260924](sft-v2-next-stage-queue-20260924/README_ZH.md)
- [sft-v2-rank16-epochs-20260924](sft-v2-rank16-epochs-20260924/README_ZH.md)
- [sft-v2-rank16-epochs-progress-20260924-001](sft-v2-rank16-epochs-progress-20260924-001/)
- [sft-v2-rank16-epochs-progress-20260924-final](sft-v2-rank16-epochs-progress-20260924-final/)
- [sft-v2-rank16-presentation-20260924](sft-v2-rank16-presentation-20260924/)
- [sft-v2-rank16-presentation-20260924-attempt01](sft-v2-rank16-presentation-20260924-attempt01/)
- [sft-v2-rank16-resume-progress-20260924-001](sft-v2-rank16-resume-progress-20260924-001/)
- [sft-v2-rank16-resume-progress-20260924-002](sft-v2-rank16-resume-progress-20260924-002/)
- [sft-v2-rank16-resume-progress-20260924-final](sft-v2-rank16-resume-progress-20260924-final/)
- [sft-v2-rank16-resumed-20260924](sft-v2-rank16-resumed-20260924/)
- [sft-v2-rank16-vs-rank8-20260924](sft-v2-rank16-vs-rank8-20260924/)
- [sft-v2-rank32-20260924](sft-v2-rank32-20260924/)
- [sft-v2-rank32-vs-rank16-20260924](sft-v2-rank32-vs-rank16-20260924/)

</details>

<details>
<summary>对照设计、验证集与结果整理 (8)</summary>

- [matrix-completion-queue-20260924](matrix-completion-queue-20260924/README_ZH.md)
- [shared-assets-preflight-20260922](shared-assets-preflight-20260922/README_ZH.md)
- [shared-assets-valid-20260924](shared-assets-valid-20260924/)
- [shared-assets-valid-20260924-presentation](shared-assets-valid-20260924-presentation/README_ZH.md)
- [validation-2026-09-22](validation-2026-09-22/README_ZH.md)
- [validation-2026-09-22-v2](validation-2026-09-22-v2/README_ZH.md)
- [validation-gap-diagnostics-20260923](validation-gap-diagnostics-20260923/README_ZH.md)
- [workbook-2026-09-22](workbook-2026-09-22/README_ZH.md)

</details>

<details>
<summary>语料、工具和其他核查记录 (17)</summary>

- [adaptive-strategy-20260924](adaptive-strategy-20260924/README_ZH.md)
- [alignment-2026-09-21](alignment-2026-09-21/README_ZH.md)
- [annotation-calibration-plan-20260923](annotation-calibration-plan-20260923/README_ZH.md)
- [critical-span-diagnosis-20260928](critical-span-diagnosis-20260928/)
- [curation-2026-09-22](curation-2026-09-22/README_ZH.md)
- [data-overlap-audit-20260923](data-overlap-audit-20260923/)
- [deepseek-repeat-20260923](deepseek-repeat-20260923/)
- [deepseek-repeat-scores-20260923](deepseek-repeat-scores-20260923/README_ZH.md)
- [deepseek-repeat-variation-20260923](deepseek-repeat-variation-20260923/README_ZH.md)
- [intake-2026-09-21](intake-2026-09-21/README_ZH.md)
- [near-overlap-sensitivity-20260923](near-overlap-sensitivity-20260923/README_ZH.md)
- [progress-review-20260924-1500](progress-review-20260924-1500/README_ZH.md)
- [reserve-qe-20260922](reserve-qe-20260922/README_ZH.md)
- [training-error-mining-20261004](training-error-mining-20261004/)
- [training-error-mining-prepare-attempt01-20261004](training-error-mining-prepare-attempt01-20261004/)
- [training-error-mining-round2-20261004](training-error-mining-round2-20261004/)
- [training-error-sampling-20261004](training-error-sampling-20261004/)

</details>

[返回项目首页](../README_ZH.md)
