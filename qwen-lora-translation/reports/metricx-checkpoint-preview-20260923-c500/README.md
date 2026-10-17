# C group 500 validation preview

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

All 200 validation translations were scored without truncation. COMET 0.83159208, BLEU 43.12830, chrF 52.76144. Mean MetricX 2.89769462 decreased from group 250, while COMET and BLEU regressed. Both remain below the fixed DeepSeek control. Intermediate development evidence only; checkpoint selection stays lowest validation MetricX after all scheduled checkpoints. All manifest hashes verified. The README navigation was added after the scoring manifest.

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
