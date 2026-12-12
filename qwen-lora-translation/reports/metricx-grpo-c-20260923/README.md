# Why did run C select group 500 without a diversity reward?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Run C started from the first supervised checkpoint and sampled four translations each for 1,003 sources, giving 4,012 candidates. In 38 groups all four rewards were identical, so the run made 965 updates.

Of four checkpoints, group 500 had the lowest mean validation MetricX and met the predeclared selection rule. A separate COMET evaluation across all 200 validation translations gave a mean of 0.83159208. BLEU was 43.12830 and chrF was 52.76144. All three scores trailed DeepSeek on the same set.

All 200 translations ended normally and none were empty. Formatting rules flagged 12 items for inspection. Whether these are errors depends on context. Reloaded values and the base file hash passed verification. Individual translations and scores remain local.

[Four checkpoints](summary.json) · [Training steps](training_steps.json) · [Compare D and F](../metricx-queue-20260922/README.md)

## Supporting files

[analysis-manifest.json](analysis-manifest.json) · [analysis-started.json](analysis-started.json) · [analyze_metricx_grpo.py](analyze_metricx_grpo.py) · [analyze_sft_ablation.py](analyze_sft_ablation.py) · [bootstrap_deltas.json](bootstrap_deltas.json) · [comet_worker.log](comet_worker.log) · [corpus_rules.py](corpus_rules.py) · [grpo_client.py](grpo_client.py) · [grpo_reward_worker.py](grpo_reward_worker.py) · [grpo_rewards.py](grpo_rewards.py) · [sft_support.py](sft_support.py)

[Back to reports](../README.md)
