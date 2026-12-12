# Did halving the learning rate help at rank 16?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

At LoRA rank 16, lowering the learning rate from `1e-5` to `5e-6` improved BLEU on the development set. The change in COMET was less clear.

| Metric | Score at the lower rate | Change from the higher rate | Paired 95% interval for the change |
|---|---:|---:|---:|
| BLEU | 42.3417 | +1.0407 | 0.0253 to 2.1299 |
| COMET | 0.83003 | +0.00491 | −0.00019 to 0.01133 |

The BLEU interval sits above zero. The COMET interval includes zero. At the lower learning rate we also compared ranks 16 and 8. Both intervals for that comparison include zero, leaving open whether the benefit of a lower rate depends on rank.

We added the lower-rate rank 16 run after seeing the other three configurations. After 1,006 updates covering 39,688 supervised tokens, validation loss was 1.34499 and chrF was 52.7639.

This comparison used one training seed and development items. The original GRPO starting point remained unchanged. [Four configurations in Chinese](../../docs/10-SFT参数对照.md) · [Full summary](factorial-summary.json) · [Training steps](factorial-training-steps.json)

Individual translations and scores stay local in `*.local.json` files.

## Supporting files

[analysis-manifest.json](analysis-manifest.json) · [analysis-started.json](analysis-started.json) · [analyze_sft_ablation.py](analyze_sft_ablation.py) · [analyze_sft_factorial.py](analyze_sft_factorial.py) · [bootstrap_deltas.json](bootstrap_deltas.json) · [comet_worker.log](comet_worker.log) · [evaluation.lock.txt](evaluation.lock.txt) · [factorial-manifest.json](factorial-manifest.json) · [grpo_client.py](grpo_client.py) · [grpo_reward_worker.py](grpo_reward_worker.py) · [grpo_rewards.py](grpo_rewards.py) · [sft_support.py](sft_support.py) · [summary.json](summary.json) · [training_steps.json](training_steps.json)

[Back to reports](../README.md)
