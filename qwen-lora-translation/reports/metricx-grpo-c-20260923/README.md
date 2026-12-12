# Run C without a diversity reward — why we chose the checkpoint at group 500

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We started run C from the first supervised model and generated four translations for each of 1,003 sources, for a total of 4,012 candidates. In 38 groups all four candidates earned the same reward, leaving no basis for preferring one over another. We updated the model on the other 965 groups.

## Why choose group 500 when group 250 scored higher on BLEU?

We chose the [selection rule](../../adapters/2026-09-22_metricx_grpo_c_01/selection.json) before comparing the four checkpoints. Each translated the same 200 validation items. We kept the one with the lowest average MetricX score. The other three columns favor higher scores.

| Groups completed | MetricX ↓ | COMET ↑ | BLEU ↑ | chrF ↑ |
|---|---:|---:|---:|---:|
| [250](../metricx-checkpoint-preview-20260923-c250/summary.json) | 2.91924 | 0.83283 | 43.577 | 53.067 |
| [500](../metricx-checkpoint-preview-20260923-c500/summary.json) | 2.89769 | 0.83159 | 43.128 | 52.761 |
| [750](../metricx-checkpoint-preview-20260923-c750/summary.json) | 2.98235 | 0.83110 | 43.160 | 52.761 |
| [1,003](../metricx-checkpoint-preview-20260923-c1003/summary.json) | 2.97935 | 0.83167 | 43.394 | 52.897 |

**Group 500 had the lowest MetricX score.** Group 250 led on the other three metrics. The final checkpoint at group 1,003 also scored higher than group 500 on those three, but neither later checkpoint improved on group 500’s MetricX score. The selected checkpoint trailed DeepSeek on COMET, BLEU and chrF.

All 200 translations ended normally and none were empty. Formatting rules flagged 12 items for inspection. Whether these are errors depends on context. We verified the values after reloading the model and checked the hash of the base model file. Individual translations and scores remain local.

[Four checkpoints](summary.json) · [Training steps](training_steps.json) · [Compare D and F](../metricx-queue-20260922/README.md)

## Supporting files

[analysis-manifest.json](analysis-manifest.json) · [analysis-started.json](analysis-started.json) · [analyze_metricx_grpo.py](analyze_metricx_grpo.py) · [analyze_sft_ablation.py](analyze_sft_ablation.py) · [bootstrap_deltas.json](bootstrap_deltas.json) · [comet_worker.log](comet_worker.log) · [corpus_rules.py](corpus_rules.py) · [grpo_client.py](grpo_client.py) · [grpo_reward_worker.py](grpo_reward_worker.py) · [grpo_rewards.py](grpo_rewards.py) · [sft_support.py](sft_support.py)

[Back to reports](../README.md)
