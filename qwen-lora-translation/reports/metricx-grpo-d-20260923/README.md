# MetricX GRPO D: completed formal result

English | [中文](README_ZH.md)

D started from original B and completed 1,003 source groups, 4,012 candidates and 982 optimizer updates; 21 zero-variance groups did not update. The four predeclared validation MetricX scores were 2.95375, 2.88786, 2.91769 and **2.88534**. The predeclared minimum-MetricX rule selected step 1,003. Adapter reload passed and base weights stayed unchanged.

| System | COMET | BLEU | chrF |
|---|---:|---:|---:|
| Original B SFT | 0.82941377 | 41.66612 | 52.41027 |
| D selected step 1,003 | **0.83365323** | **43.76303** | **53.82891** |
| DeepSeek Flash | 0.84656762 | 46.34729 | 55.41035 |

Against original B, D gains 0.00423947 COMET (paired 95% interval +0.00031367 to +0.00792574) and 2.09691 BLEU (+1.30190 to +2.91646). These intervals subtract `B_minus_E` from `D_minus_E` for each of the same 2,000 group-bootstrap draws stored in `bootstrap_deltas.json`. Against DeepSeek, D remains lower by 0.01291439 COMET (−0.02169036 to −0.00460521) and 2.58426 BLEU (−3.55091 to −0.84000). Better MetricX training reward did not close this gap.

All 200 selected translations were scored in full, with no empty or capped output; eight structural-risk flags await human review. Fourteen analysis-file hashes, 200 record IDs/scores, training order and checkpoint selection were verified. Complete step-250/500/750 previews remain separate. This repeatedly inspected development set uses one seed and unadjusted descriptive intervals; final test/challenge and human review remain unused.

<!-- directory-readme: v1 -->

| File | Purpose |
|---|---|
| [analysis-manifest.json](analysis-manifest.json) | Sealed analysis files |
| `D_selected_scores.local.json` (local only) | Complete translations or item scores |
| [analysis-started.json](analysis-started.json) | Training and analysis evidence |
| [analyze_metricx_grpo.py](analyze_metricx_grpo.py) | Training and analysis evidence |
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | Training and analysis evidence |
| [bootstrap_deltas.json](bootstrap_deltas.json) | Training and analysis evidence |
| [comet_worker.log](comet_worker.log) | Training and analysis evidence |
| `comparison.local.json` (local only) | Complete translations or item scores |
| [corpus_rules.py](corpus_rules.py) | Training and analysis evidence |
| [grpo_client.py](grpo_client.py) | Training and analysis evidence |
| [grpo_reward_worker.py](grpo_reward_worker.py) | Training and analysis evidence |
| [grpo_rewards.py](grpo_rewards.py) | Training and analysis evidence |
| [sft_support.py](sft_support.py) | Training and analysis evidence |
| [summary.json](summary.json) | Metrics, intervals and all checkpoints |
| [training_steps.json](training_steps.json) | Training and analysis evidence |
