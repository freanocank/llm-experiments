# C第500组开发预览

[English](README.md) | 中文

<!-- directory-readme: v1 -->

完整200条译文已无截断评分：COMET 0.83159208、BLEU 43.12830、chrF 52.76144。平均MetricX为2.89769462，相对第250组降低，但COMET和BLEU反而下降，仍低于固定DeepSeek对照。这是中途开发证据；全部预定检查点完成后仍按验证MetricX最低值选择。评分清单全部哈希已复核。导航README在评分清单生成后添加。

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
