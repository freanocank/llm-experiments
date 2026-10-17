# Fourth SFT parameter cell

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The fourth cell completed 1,006 updates and 39,688 supervised tokens. Rank16 with lr5e-6 scored COMET 0.83003, BLEU 42.3417 and chrF 52.7639 on all 200 validation items. Lowering lr at rank16 increased mean COMET by 0.00491 (paired 95% interval -0.00019 to 0.01133) and BLEU by 1.0407 (0.0253 to 2.1299). Rank comparisons at the lower learning rate and the factorial interaction remain inconclusive. This was a post-hoc fourth cell with one seed; the original B and GRPO initialization remain unchanged.

- `analysis-manifest.json`
- `analysis-started.json`
- `analyze_sft_ablation.py`
- `analyze_sft_factorial.py`
- `bootstrap_deltas.json`
- `comet_worker.log`
- `comparison.local.json`
- `evaluation.lock.txt`
- `factorial-comparison.local.json`
- `factorial-manifest.json`
- `factorial-summary.json`
- `factorial-training-steps.json`
- `grpo_client.py`
- `grpo_reward_worker.py`
- `grpo_rewards.py`
- `rank16_lr5e6_scores.local.json`
- `sft_support.py`
- `summary.json`
- `training_steps.json`

[Parent](../README.md)
