# Completed MetricX GRPO C results

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

C completed 1003 groups / 4012 candidates, with 965 optimizer updates and 38 zero-variance groups. All four checkpoints are retained; lowest validation MetricX selects group 500. Independent COMET recomputation over all 200 selected outputs is 0.83159208, BLEU 43.12830, chrF 52.76144, below DeepSeek. No capped or empty selected translations; 12 structural flags require review and are not certified errors. Native reload and unchanged base-weight checks passed. Manifest, checkpoint hashes and complete scoring verified. This analysis actually ran; validation results do not establish independent-test superiority.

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
