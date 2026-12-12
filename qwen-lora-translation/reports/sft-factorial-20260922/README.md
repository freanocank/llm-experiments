# Did halving the learning rate help at rank 16?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

After examining the first three configurations, we tested a fourth combination. LoRA rank 16 and a learning rate of `5e-6` gave validation loss 1.34499, COMET 0.83003, BLEU 42.3417 and chrF 52.7639 after 1,006 updates covering 39,688 supervised tokens.

Against the same rank at `1e-5`, BLEU rose by 1.0407 with a paired 95% interval of [0.0253, 2.1299]. COMET rose by 0.00491, but its interval [−0.00019, 0.01133] includes zero. At the lower rate, both intervals for rank 16 versus rank 8 include zero. The data do not establish a clear interaction.

This comparison used one training seed and development items. The original GRPO starting point remained unchanged. [Four configurations in Chinese](../../docs/10-SFT参数对照.md) · [Full summary](factorial-summary.json) · [Training steps](factorial-training-steps.json)

Individual translations and scores stay local in `*.local.json` files.

## Supporting files

[analysis-manifest.json](analysis-manifest.json) · [analysis-started.json](analysis-started.json) · [analyze_sft_ablation.py](analyze_sft_ablation.py) · [analyze_sft_factorial.py](analyze_sft_factorial.py) · [bootstrap_deltas.json](bootstrap_deltas.json) · [comet_worker.log](comet_worker.log) · [evaluation.lock.txt](evaluation.lock.txt) · [factorial-manifest.json](factorial-manifest.json) · [grpo_client.py](grpo_client.py) · [grpo_reward_worker.py](grpo_reward_worker.py) · [grpo_rewards.py](grpo_rewards.py) · [sft_support.py](sft_support.py) · [summary.json](summary.json) · [training_steps.json](training_steps.json)

[Back to reports](../README.md)
