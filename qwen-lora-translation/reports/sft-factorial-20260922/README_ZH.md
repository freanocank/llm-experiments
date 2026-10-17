# SFT参数矩阵第四格

[English](README.md) | 中文

<!-- directory-readme: v1 -->

新增第四格已完成：rank16＋lr5e-6，1,006步、39,688监督token；轮末valid loss 1.34499，COMET 0.83003、BLEU 42.3417、chrF 52.7639。相对rank16／lr1e-5：COMET差+0.00491（95%区间−0.00019至+0.01133），BLEU差+1.0407（+0.0253至+2.1299）。相对rank8／lr5e-6的COMET与BLEU区间均跨零，rank与学习率交互差区间也跨零。保留单种子、看过前三组后追加的开发集探索限制，不更换原B／GRPO初始化。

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

[Parent](../README_ZH.md)
