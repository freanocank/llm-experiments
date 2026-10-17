# C group 750 validation preview

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

All 200 validation translations scored without truncation: COMET 0.83110101, BLEU 43.15982, chrF 52.76133. MetricX 2.98235074. Both COMET and BLEU remain below DeepSeek. Checkpoint 500 has the lowest MetricX so far; final selection waits for the predeclared endpoint. Paired group intervals are descriptive, not adjusted for validation exploration. Original output and all 10 manifest files verified. README added after the scoring manifest.

- [analyze_sft_ablation.py](analyze_sft_ablation.py)
- [comet_worker.log](comet_worker.log)
- `comparison.local.json` (local text)
- [grpo_client.py](grpo_client.py)
- [grpo_reward_worker.py](grpo_reward_worker.py)
- [grpo_rewards.py](grpo_rewards.py)
- [manifest.json](manifest.json)
- [score_metricx_checkpoint.py](score_metricx_checkpoint.py)
- [sft_support.py](sft_support.py)
- [summary.json](summary.json)
- `validation_snapshot.local.json` (local text)
