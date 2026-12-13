# Results by research question

English | [中文](README_ZH.md) · [Game translation](../README.md) / `reports/`

<!-- directory-readme: v1 -->

**The same Seed44 checkpoint ranked differently on two tests.** It trailed the ten-run DeepSeek mean on all three metrics for [300 regular items](independent-test300-20260927/summary.json) and led on all three for [100 challenge items](challenge100-20261012/summary.json). The table also covers two other training comparisons.

## Did training help?

| Comparison | Observation | Evidence |
|---|---|---|
| Initial training, 200 validation items | Qwen’s COMET rose from 0.8168 to 0.8294. Validation influenced checkpoint selection. | [Training curves](sft-2026-09-22-v2/README.md) and [three-system validation](validation-2026-09-22-v2/README.md) |
| Different seeds, 300 regular items | Seeds 42 and 43 each had one overlong output, preventing a three-seed COMET mean. Seed44 trailed the ten-run DeepSeek mean on all three metrics. | [Regular results](independent-test300-20260927/summary.json) and [full-text capacity](independent-test300-20260927/full-text-capacity.json) |
| Fixed Seed44, 100 challenge items | The ranking reversed on these difficult items. All 1,300 translations were scored. Independent blind review is incomplete. | [Challenge results](challenge100-20261012/summary.json), [score checks](challenge100-queue-20261012/metrics-independent-audit.json) and [reference limitations](challenge100-validity-review-20261012/coverage-scorecard.md) |
| Further training on 61 preference pairs | Some training examples improved while aggregate development and previously seen test results declined. Averaging the two sets of LoRA parameters also produced lower scores than the original Seed44 checkpoint. | [Preference training](seed44-semantic-queue-20261014/closure.json) and [parameter averaging](seed44-half-mix-queue-20261014/closure.json) |

[November’s format review](replay-structure-review-20261117/README.md) asked whether revisiting lines with complex variables improved formatting. The checks flagged six of 500 translations in each run. Four of the same passages triggered flags in both runs. Reviewers would need to inspect the translations to tell which flags indicate errors.

We began with 1,006 supervised examples. We used scores from the [review of 9,255 reserve translations](reserve-qe-20260922/README.md) to guide selection. The training set grew [in two stages](../data/prepared/README.md), first to 6,463 examples and then to 6,928.

## Recalculate the comparisons from the published scores

Run this Python 3 snippet in `reports/` to read the two summaries. It prints Seed44’s score and the arithmetic mean of ten DeepSeek runs for each metric. Each round translated the same sources.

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

Expected COMET values are 0.83346 and 0.84591 on the regular test, then 0.86487 and 0.84801 on the challenge. This checks the published summaries without rescoring any translations.

## Browse by purpose

<details>
<summary>100-item challenge and score checks (4)</summary>

- [challenge100-20261012 (中文)](challenge100-20261012/README_ZH.md)
- [challenge100-format-ablation-20261012](challenge100-format-ablation-20261012/)
- [challenge100-queue-20261012](challenge100-queue-20261012/)
- [challenge100-validity-review-20261012](challenge100-validity-review-20261012/)

</details>

<details>
<summary>300-item regular test and verification (2)</summary>

- [independent-test300-20260927 (中文)](independent-test300-20260927/README_ZH.md)
- [independent-test300-queue-20260927 (中文)](independent-test300-queue-20260927/README_ZH.md)

</details>

<details>
<summary>Training seeds and Seed44 follow-ups (10)</summary>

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
<summary>Terminology, replay and span weighting (14)</summary>

- [independent-replay-20261004 (中文)](independent-replay-20261004/README_ZH.md)
- [independent-replay-queue-20261004 (中文)](independent-replay-queue-20261004/README_ZH.md)
- [literal-weight-20260928 (中文)](literal-weight-20260928/README_ZH.md)
- [literal-weight-queue-20260928](literal-weight-queue-20260928/)
- [literal-weight-queue-20260928-v2 (中文)](literal-weight-queue-20260928-v2/README_ZH.md)
- [replay-data-diagnosis-20260927](replay-data-diagnosis-20260927/)
- [replay-dose-20260928-v2](replay-dose-20260928-v2/)
- [replay-dose-queue-20260928 (中文)](replay-dose-queue-20260928/README_ZH.md)
- [replay-dose-queue-20260928-v2 (中文)](replay-dose-queue-20260928-v2/README_ZH.md)
- [replay-lr-20260928](replay-lr-20260928/)
- [replay-lr-queue-20260928 (中文)](replay-lr-queue-20260928/README_ZH.md)
- [replay-pilot-20260927](replay-pilot-20260927/)
- [replay-pilot-queue-20260927 (中文)](replay-pilot-queue-20260927/README_ZH.md)
- [replay-structure-review-20261117](replay-structure-review-20261117/README.md)

</details>

<details>
<summary>Error spans, prefixes and numerical precision (32)</summary>

- [error-span-anchor-20261009](error-span-anchor-20261009/)
- [error-span-anchor-greedy-diagnostic-20261009](error-span-anchor-greedy-diagnostic-20261009/)
- [error-span-anchor-queue-20261009 (中文)](error-span-anchor-queue-20261009/README_ZH.md)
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
- [error-token-ul-v9-queue-20261009 (中文)](error-token-ul-v9-queue-20261009/README_ZH.md)
- [final-relation-greedy-20261009](final-relation-greedy-20261009/)
- [final-relation-sft-20261009](final-relation-sft-20261009/)
- [final-relation-sft-evaluation-v2-20261009 (中文)](final-relation-sft-evaluation-v2-20261009/README_ZH.md)
- [final-relation-sft-queue-20261009](final-relation-sft-queue-20261009/)
- [generation-precision-path-20261009](generation-precision-path-20261009/)
- [greedy-prefix-branch-diagnostic-20261009](greedy-prefix-branch-diagnostic-20261009/)
- [precision-free-generation-20261009](precision-free-generation-20261009/)
- [relation-family-coverage-20261009](relation-family-coverage-20261009/)
- [ul-context-refresh-20261009](ul-context-refresh-20261009/)
- [ul-context-refresh-greedy-diagnostic-20261009](ul-context-refresh-greedy-diagnostic-20261009/)
- [ul-context-refresh-queue-20261009 (中文)](ul-context-refresh-queue-20261009/README_ZH.md)
- [ul-gradient-contribution-20261009](ul-gradient-contribution-20261009/)
- [ul-gradient-contribution-v2-20261009 (中文)](ul-gradient-contribution-v2-20261009/README_ZH.md)
- [ul-gradient-contribution-v3-20261009 (中文)](ul-gradient-contribution-v3-20261009/README_ZH.md)
- [ul-prefix-coverage-20261009](ul-prefix-coverage-20261009/)

</details>

<details>
<summary>Preferences, observed errors and training coverage (37)</summary>

- [coverage-accum-20261003 (中文)](coverage-accum-20261003/README_ZH.md)
- [coverage-accum-queue-20261003 (中文)](coverage-accum-queue-20261003/README_ZH.md)
- [coverage-dpo-20261003-v2 (中文)](coverage-dpo-20261003-v2/README_ZH.md)
- [coverage-dpo-queue-20261003 (中文)](coverage-dpo-queue-20261003/README_ZH.md)
- [coverage-dpo-queue-20261003-v2 (中文)](coverage-dpo-queue-20261003-v2/README_ZH.md)
- [coverage-preference-mining-20261003](coverage-preference-mining-20261003/)
- [deployment-error-dpo-20261008 (中文)](deployment-error-dpo-20261008/README_ZH.md)
- [deployment-error-greedy-diagnostic-20261008 (中文)](deployment-error-greedy-diagnostic-20261008/README_ZH.md)
- [deployment-error-greedy-diagnostic-v2-20261008 (中文)](deployment-error-greedy-diagnostic-v2-20261008/README_ZH.md)
- [deployment-error-mining-20261008](deployment-error-mining-20261008/)
- [deployment-error-mining-round2-20261008](deployment-error-mining-round2-20261008/)
- [deployment-error-queue-20261008 (中文)](deployment-error-queue-20261008/README_ZH.md)
- [deployment-priority-20261009](deployment-priority-20261009/)
- [deployment-priority-greedy-diagnostic-20261009](deployment-priority-greedy-diagnostic-20261009/)
- [deployment-priority-queue-20261009 (中文)](deployment-priority-queue-20261009/README_ZH.md)
- [deployment-round2-greedy-diagnostic-v2-20261008](deployment-round2-greedy-diagnostic-v2-20261008/)
- [deployment-round2-preparation-20261008](deployment-round2-preparation-20261008/)
- [deployment-round2-v2-20261008](deployment-round2-v2-20261008/)
- [deployment-round2-v2-queue-20261008 (中文)](deployment-round2-v2-queue-20261008/README_ZH.md)
- [deployment-sft-20261008](deployment-sft-20261008/)
- [deployment-sft-greedy-diagnostic-20261008](deployment-sft-greedy-diagnostic-20261008/)
- [deployment-sft-queue-20261008 (中文)](deployment-sft-queue-20261008/README_ZH.md)
- [dpo-retention-20260929-v2](dpo-retention-20260929-v2/)
- [dpo-retention-queue-20260929 (中文)](dpo-retention-queue-20260929/README_ZH.md)
- [dpo-retention-queue-20260929-v2 (中文)](dpo-retention-queue-20260929-v2/README_ZH.md)
- [error-coverage-20261004](error-coverage-20261004/README.md)
- [error-coverage-low-lr-20261006](error-coverage-low-lr-20261006/README.md)
- [error-coverage-low-lr-queue-20261006 (中文)](error-coverage-low-lr-queue-20261006/README_ZH.md)
- [error-coverage-queue-20261004 (中文)](error-coverage-queue-20261004/README_ZH.md)
- [negative-refresh-greedy-diagnostic-20261008](negative-refresh-greedy-diagnostic-20261008/)
- [negative-refresh-queue-20261008](negative-refresh-queue-20261008/)
- [negative-refresh-v2-20261008](negative-refresh-v2-20261008/)
- [negative-refresh-v2-queue-20261008 (中文)](negative-refresh-v2-queue-20261008/README_ZH.md)
- [semantic-dpo-20260928-v2 (中文)](semantic-dpo-20260928-v2/README_ZH.md)
- [semantic-dpo-queue-20260928 (中文)](semantic-dpo-queue-20260928/README_ZH.md)
- [semantic-dpo-queue-20260928-v2 (中文)](semantic-dpo-queue-20260928-v2/README_ZH.md)
- [semantic-preference-mining-20260928](semantic-preference-mining-20260928/)

</details>

<details>
<summary>GRPO, rewards and scoring models (38)</summary>

- [comet-capacity-20260922](comet-capacity-20260922/README.md)
- [completed-g-low-sft-archive-20260924](completed-g-low-sft-archive-20260924/)
- [grpo-half-lr-replication-queue-20260927 (中文)](grpo-half-lr-replication-queue-20260927/README_ZH.md)
- [grpo-low-lr-archive-20260927](grpo-low-lr-archive-20260927/)
- [grpo-low-lr-queue-20260924 (中文)](grpo-low-lr-queue-20260924/README_ZH.md)
- [grpo-low-lr-queue-20260924-v2 (中文)](grpo-low-lr-queue-20260924-v2/README_ZH.md)
- [grpo-low-lr-review-20260927](grpo-low-lr-review-20260927/)
- [grpo-queue-2026-09-22](grpo-queue-2026-09-22/README.md)
- [grpo-queue-2026-09-22-v4](grpo-queue-2026-09-22-v4/README.md)
- [metricx-checkpoint-preview-20260923-c1003](metricx-checkpoint-preview-20260923-c1003/README.md)
- [metricx-checkpoint-preview-20260923-c250](metricx-checkpoint-preview-20260923-c250/README.md)
- [metricx-checkpoint-preview-20260923-c500](metricx-checkpoint-preview-20260923-c500/README.md)
- [metricx-checkpoint-preview-20260923-c750](metricx-checkpoint-preview-20260923-c750/README.md)
- [metricx-checkpoint-preview-20260923-d250](metricx-checkpoint-preview-20260923-d250/README.md)
- [metricx-checkpoint-preview-20260923-d500](metricx-checkpoint-preview-20260923-d500/README.md)
- [metricx-checkpoint-preview-20260923-d750](metricx-checkpoint-preview-20260923-d750/README.md)
- [metricx-checkpoint-preview-20260923-f250](metricx-checkpoint-preview-20260923-f250/README.md)
- [metricx-checkpoint-preview-20260923-f500](metricx-checkpoint-preview-20260923-f500/README.md)
- [metricx-checkpoint-preview-20260923-f750](metricx-checkpoint-preview-20260923-f750/README.md)
- [metricx-grpo-c-20260923](metricx-grpo-c-20260923/README.md)
- [metricx-grpo-d-20260923](metricx-grpo-d-20260923/README.md)
- [metricx-grpo-f-20260923](metricx-grpo-f-20260923/README.md)
- [metricx-preflight-20260922](metricx-preflight-20260922/README.md)
- [metricx-progress-20260923-001](metricx-progress-20260923-001/README.md)
- [metricx-progress-20260923-002](metricx-progress-20260923-002/README.md)
- [metricx-progress-20260923-003](metricx-progress-20260923-003/README.md)
- [metricx-progress-d-20260923-001](metricx-progress-d-20260923-001/README.md)
- [metricx-progress-d-20260923-002](metricx-progress-d-20260923-002/README.md)
- [metricx-progress-f-20260923-001](metricx-progress-f-20260923-001/README.md)
- [metricx-progress-f-20260923-final](metricx-progress-f-20260923-final/README.md)
- [metricx-queue-20260922](metricx-queue-20260922/README.md)
- [metricx-reward-gate-20260922](metricx-reward-gate-20260922/README.md)
- [strong-sft-grpo-g-20260924](strong-sft-grpo-g-20260924/)
- [strong-sft-grpo-g-progress-20260924-final](strong-sft-grpo-g-progress-20260924-final/)
- [strong-sft-grpo-low-lr-20260924](strong-sft-grpo-low-lr-20260924/)
- [strong-sft-grpo-low-lr-progress-20260924-final](strong-sft-grpo-low-lr-progress-20260924-final/)
- [strong-sft-grpo-queue-20260924 (中文)](strong-sft-grpo-queue-20260924/README_ZH.md)
- [strong-sft-grpo-recovery-20260924 (中文)](strong-sft-grpo-recovery-20260924/README_ZH.md)

</details>

<details>
<summary>Supervised tuning, data expansion and hyperparameters (90)</summary>

- [depth32-repeat-gap-20260923 (中文)](depth32-repeat-gap-20260923/README_ZH.md)
- [sft-2026-09-22](sft-2026-09-22/README.md)
- [sft-2026-09-22-v2](sft-2026-09-22-v2/README.md)
- [sft-ablation-2026-09-22](sft-ablation-2026-09-22/README.md)
- [sft-epochs-2026-09-22](sft-epochs-2026-09-22/README.md)
- [sft-expanded-continue-progress-20260923-001](sft-expanded-continue-progress-20260923-001/README.md)
- [sft-expanded-continue-progress-20260923-002](sft-expanded-continue-progress-20260923-002/README.md)
- [sft-expanded-continue-progress-20260923-003](sft-expanded-continue-progress-20260923-003/README.md)
- [sft-expanded-continue-progress-20260923-004](sft-expanded-continue-progress-20260923-004/README.md)
- [sft-expanded-continue-progress-20260923-005](sft-expanded-continue-progress-20260923-005/README.md)
- [sft-expanded-depth32-lore-ui-progress-20260923-001 (中文)](sft-expanded-depth32-lore-ui-progress-20260923-001/README_ZH.md)
- [sft-expanded-depth32-lore-ui-progress-20260923-002 (中文)](sft-expanded-depth32-lore-ui-progress-20260923-002/README_ZH.md)
- [sft-expanded-depth32-lore-ui-progress-20260923-003 (中文)](sft-expanded-depth32-lore-ui-progress-20260923-003/README_ZH.md)
- [sft-expanded-depth32-lore-ui-progress-20260923-final (中文)](sft-expanded-depth32-lore-ui-progress-20260923-final/README_ZH.md)
- [sft-expanded-depth32-lore-ui-queue-20260923](sft-expanded-depth32-lore-ui-queue-20260923/)
- [sft-expanded-depth32-lore-ui-rank16-progress-20260923-001 (中文)](sft-expanded-depth32-lore-ui-rank16-progress-20260923-001/README_ZH.md)
- [sft-expanded-depth32-lore-ui-rank16-progress-20260923-002 (中文)](sft-expanded-depth32-lore-ui-rank16-progress-20260923-002/README_ZH.md)
- [sft-expanded-depth32-lore-ui-rank16-queue-20260923](sft-expanded-depth32-lore-ui-rank16-queue-20260923/)
- [sft-expanded-depth32-lore-ui-vs-v1-20260923 (中文)](sft-expanded-depth32-lore-ui-vs-v1-20260923/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-001 (中文)](sft-expanded-depth32-progress-20260923-001/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-002 (中文)](sft-expanded-depth32-progress-20260923-002/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-003 (中文)](sft-expanded-depth32-progress-20260923-003/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-004 (中文)](sft-expanded-depth32-progress-20260923-004/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-005 (中文)](sft-expanded-depth32-progress-20260923-005/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-006 (中文)](sft-expanded-depth32-progress-20260923-006/README_ZH.md)
- [sft-expanded-depth32-progress-20260923-final (中文)](sft-expanded-depth32-progress-20260923-final/README_ZH.md)
- [sft-expanded-depth32-queue-20260923](sft-expanded-depth32-queue-20260923/)
- [sft-expanded-depth32-queue-20260923-attempt02](sft-expanded-depth32-queue-20260923-attempt02/)
- [sft-expanded-depth32-rank16-progress-20260923-001 (中文)](sft-expanded-depth32-rank16-progress-20260923-001/README_ZH.md)
- [sft-expanded-depth32-rank16-progress-20260923-002 (中文)](sft-expanded-depth32-rank16-progress-20260923-002/README_ZH.md)
- [sft-expanded-depth32-rank16-progress-20260923-003 (中文)](sft-expanded-depth32-rank16-progress-20260923-003/README_ZH.md)
- [sft-expanded-depth32-rank16-progress-20260923-004 (中文)](sft-expanded-depth32-rank16-progress-20260923-004/README_ZH.md)
- [sft-expanded-depth32-rank16-progress-20260923-final](sft-expanded-depth32-rank16-progress-20260923-final/)
- [sft-expanded-depth32-rank16-queue-20260923](sft-expanded-depth32-rank16-queue-20260923/)
- [sft-expanded-depth32-rank16-queue-20260923-attempt02](sft-expanded-depth32-rank16-queue-20260923-attempt02/)
- [sft-expanded-depth32-rank16-vs-rank8-20260923 (中文)](sft-expanded-depth32-rank16-vs-rank8-20260923/README_ZH.md)
- [sft-expanded-depth32-vs-fresh-20260923 (中文)](sft-expanded-depth32-vs-fresh-20260923/README_ZH.md)
- [sft-expanded-expanded_continue-20260923](sft-expanded-expanded_continue-20260923/README.md)
- [sft-expanded-expanded_depth32-20260923 (中文)](sft-expanded-expanded_depth32-20260923/README_ZH.md)
- [sft-expanded-expanded_depth32_lore_ui-20260923 (中文)](sft-expanded-expanded_depth32_lore_ui-20260923/README_ZH.md)
- [sft-expanded-expanded_depth32_rank16-20260923 (中文)](sft-expanded-expanded_depth32_rank16-20260923/README_ZH.md)
- [sft-expanded-expanded_fresh-20260923](sft-expanded-expanded_fresh-20260923/README.md)
- [sft-expanded-expanded_lr1e5-20260923 (中文)](sft-expanded-expanded_lr1e5-20260923/README_ZH.md)
- [sft-expanded-expanded_lr2p5e6-20260923](sft-expanded-expanded_lr2p5e6-20260923/README.md)
- [sft-expanded-expanded_rank16-20260923](sft-expanded-expanded_rank16-20260923/README.md)
- [sft-expanded-lr1e5-progress-20260923-001](sft-expanded-lr1e5-progress-20260923-001/README.md)
- [sft-expanded-lr1e5-progress-20260923-002 (中文)](sft-expanded-lr1e5-progress-20260923-002/README_ZH.md)
- [sft-expanded-lr1e5-progress-20260923-final](sft-expanded-lr1e5-progress-20260923-final/)
- [sft-expanded-lr1e5-progress-20260923-final-v2 (中文)](sft-expanded-lr1e5-progress-20260923-final-v2/README_ZH.md)
- [sft-expanded-lr1e5-queue-20260923](sft-expanded-lr1e5-queue-20260923/)
- [sft-expanded-lr1e5-queue-20260923-attempt02](sft-expanded-lr1e5-queue-20260923-attempt02/)
- [sft-expanded-lr1e5-vs-fresh-20260923 (中文)](sft-expanded-lr1e5-vs-fresh-20260923/README_ZH.md)
- [sft-expanded-lr2p5e6-progress-20260923-001](sft-expanded-lr2p5e6-progress-20260923-001/README.md)
- [sft-expanded-lr2p5e6-progress-20260923-002](sft-expanded-lr2p5e6-progress-20260923-002/README.md)
- [sft-expanded-lr2p5e6-progress-20260923-003](sft-expanded-lr2p5e6-progress-20260923-003/README.md)
- [sft-expanded-lr2p5e6-progress-20260923-004](sft-expanded-lr2p5e6-progress-20260923-004/README.md)
- [sft-expanded-lr2p5e6-progress-20260923-005](sft-expanded-lr2p5e6-progress-20260923-005/README.md)
- [sft-expanded-lr2p5e6-queue-20260923](sft-expanded-lr2p5e6-queue-20260923/README.md)
- [sft-expanded-lr2p5e6-vs-fresh-20260923](sft-expanded-lr2p5e6-vs-fresh-20260923/README.md)
- [sft-expanded-matched-control-both-20260923](sft-expanded-matched-control-both-20260923/README.md)
- [sft-expanded-matched-control-fresh-20260923](sft-expanded-matched-control-fresh-20260923/README.md)
- [sft-expanded-matched-control-preflight-20260923](sft-expanded-matched-control-preflight-20260923/README.md)
- [sft-expanded-progress-20260923-001](sft-expanded-progress-20260923-001/README.md)
- [sft-expanded-rank16-progress-20260923-001](sft-expanded-rank16-progress-20260923-001/README.md)
- [sft-expanded-rank16-progress-20260923-002](sft-expanded-rank16-progress-20260923-002/README.md)
- [sft-expanded-rank16-progress-20260923-final](sft-expanded-rank16-progress-20260923-final/README.md)
- [sft-expanded-rank16-queue-20260923](sft-expanded-rank16-queue-20260923/)
- [sft-expanded-rank16-queue-20260923-attempt02](sft-expanded-rank16-queue-20260923-attempt02/)
- [sft-expanded-rank16-vs-fresh-20260923](sft-expanded-rank16-vs-fresh-20260923/README.md)
- [sft-expansion-capacity-20260923 (中文)](sft-expansion-capacity-20260923/README_ZH.md)
- [sft-expansion-queue-20260923](sft-expansion-queue-20260923/README.md)
- [sft-factorial-20260922](sft-factorial-20260922/README.md)
- [sft-luna-selection-20260923](sft-luna-selection-20260923/)
- [sft-luna-selection-queue-20260923](sft-luna-selection-queue-20260923/)
- [sft-v2-low-lr-20260924 (中文)](sft-v2-low-lr-20260924/README_ZH.md)
- [sft-v2-low-lr-progress-20260924-final](sft-v2-low-lr-progress-20260924-final/)
- [sft-v2-low-lr-queue-20260924 (中文)](sft-v2-low-lr-queue-20260924/README_ZH.md)
- [sft-v2-next-stage-queue-20260924 (中文)](sft-v2-next-stage-queue-20260924/README_ZH.md)
- [sft-v2-rank16-epochs-20260924 (中文)](sft-v2-rank16-epochs-20260924/README_ZH.md)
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
<summary>Comparisons, validation and reporting (8)</summary>

- [matrix-completion-queue-20260924 (中文)](matrix-completion-queue-20260924/README_ZH.md)
- [shared-assets-preflight-20260922](shared-assets-preflight-20260922/README.md)
- [shared-assets-valid-20260924](shared-assets-valid-20260924/)
- [shared-assets-valid-20260924-presentation (中文)](shared-assets-valid-20260924-presentation/README_ZH.md)
- [validation-2026-09-22](validation-2026-09-22/README.md)
- [validation-2026-09-22-v2](validation-2026-09-22-v2/README.md)
- [validation-gap-diagnostics-20260923](validation-gap-diagnostics-20260923/README.md)
- [workbook-2026-09-22](workbook-2026-09-22/README.md)

</details>

<details>
<summary>Corpus, tools and other checks (17)</summary>

- [adaptive-strategy-20260924 (中文)](adaptive-strategy-20260924/README_ZH.md)
- [alignment-2026-09-21](alignment-2026-09-21/README.md)
- [annotation-calibration-plan-20260923 (中文)](annotation-calibration-plan-20260923/README_ZH.md)
- [critical-span-diagnosis-20260928](critical-span-diagnosis-20260928/)
- [curation-2026-09-22](curation-2026-09-22/README.md)
- [data-overlap-audit-20260923](data-overlap-audit-20260923/)
- [deepseek-repeat-20260923](deepseek-repeat-20260923/)
- [deepseek-repeat-scores-20260923 (中文)](deepseek-repeat-scores-20260923/README_ZH.md)
- [deepseek-repeat-variation-20260923 (中文)](deepseek-repeat-variation-20260923/README_ZH.md)
- [intake-2026-09-21](intake-2026-09-21/README.md)
- [near-overlap-sensitivity-20260923 (中文)](near-overlap-sensitivity-20260923/README_ZH.md)
- [progress-review-20260924-1500 (中文)](progress-review-20260924-1500/README_ZH.md)
- [reserve-qe-20260922](reserve-qe-20260922/README.md)
- [training-error-mining-20261004](training-error-mining-20261004/)
- [training-error-mining-prepare-attempt01-20261004](training-error-mining-prepare-attempt01-20261004/)
- [training-error-mining-round2-20261004](training-error-mining-round2-20261004/)
- [training-error-sampling-20261004](training-error-sampling-20261004/)

</details>

[Back to the translation study](../README.md)
