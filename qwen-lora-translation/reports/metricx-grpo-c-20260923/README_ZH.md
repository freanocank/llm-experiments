# MetricX GRPO C正式结果

[English](README.md) | 中文

<!-- directory-readme: v1 -->

C完成1003组、4012候选、965次参数更新，38组奖励零方差不更新。四个预定检查点齐全，MetricX最低规则选中500组。所选版本完整200条独立COMET重算为0.83159208，BLEU43.12830、chrF52.76144，未超过DeepSeek。生成无封顶、无空译文，结构筛查12条风险仅供复核，不是已确认错误。数值重载与基座哈希验证通过。运行清单、权重及完整评分均已检查；分析真正执行完成。图表与逐条评价见现有Excel，正式指标不等于独立测试结论。

- `C_selected_scores.local.json` (local text)
- [analysis-manifest.json](analysis-manifest.json)
- [analysis-started.json](analysis-started.json)
- [analyze_metricx_grpo.py](analyze_metricx_grpo.py)
- [analyze_sft_ablation.py](analyze_sft_ablation.py)
- [bootstrap_deltas.json](bootstrap_deltas.json)
- [comet_worker.log](comet_worker.log)
- `comparison.local.json` (local text)
- [corpus_rules.py](corpus_rules.py)
- [grpo_client.py](grpo_client.py)
- [grpo_reward_worker.py](grpo_reward_worker.py)
- [grpo_rewards.py](grpo_rewards.py)
- [sft_support.py](sft_support.py)
- [summary.json](summary.json)
- [training_steps.json](training_steps.json)
