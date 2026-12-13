# Finding the settings actually used

English | [中文](README_ZH.md) · [Game translation](../README.md) / `configs/`

<!-- directory-readme: v1 -->

The [run records](../runs/README.md) identify the configuration behind each result. We kept earlier proposals and amendments so readers can trace changes after a failed run. For instance, the [first supervised run](../runs/2026-09-22_sft_01/inputs/config.json) used MLX-VLM, although the [original plan](mlx_lora.proposed.yaml) specified MLX-LM.

| Question | Start here |
|---|---|
| How did six systems receive project guidance? | The [original design](comparison_arms.json) describes two prompt conditions. Its status reflects that stage. |
| Where did Seed44 start? | The [GRPO settings](grpo_half_lr_seed44_20260927.json) identify SFT step 6,928, the seed, learning rate and selection rule. |
| Why retain three seeds on 300 items? | The [regular test protocol](independent_test300_20260927.json) defines comparisons and treatment of long outputs. |
| How was overlap checked for 100 difficult items? | Read the [challenge protocol](challenge100_20261012.json), [isolation amendment](challenge100_isolation_amendment_20261012.json) and [API settings](challenge100_api_20261012.json) together. |
| Did later experiments retrain the model? | [Preference training](seed44_semantic_20261014.json) updated parameters. [Averaging the two LoRA parameter sets](seed44_half_mix_20261014.json) took no further gradient steps. |

## Browse by purpose

<details>
<summary>100-item challenge and score checks (3)</summary>

- [challenge100_20261012.json](challenge100_20261012.json)
- [challenge100_api_20261012.json](challenge100_api_20261012.json)
- [challenge100_isolation_amendment_20261012.json](challenge100_isolation_amendment_20261012.json)

</details>

<details>
<summary>300-item regular test and verification (2)</summary>

- [independent_confirmation_candidates_20260927.json](independent_confirmation_candidates_20260927.json)
- [independent_test300_20260927.json](independent_test300_20260927.json)

</details>

<details>
<summary>Training seeds and Seed44 follow-ups (4)</summary>

- [grpo_half_lr_seed43_20260927.json](grpo_half_lr_seed43_20260927.json)
- [grpo_half_lr_seed44_20260927.json](grpo_half_lr_seed44_20260927.json)
- [seed44_half_mix_20261014.json](seed44_half_mix_20261014.json)
- [seed44_semantic_20261014.json](seed44_semantic_20261014.json)

</details>

<details>
<summary>Terminology, replay and span weighting (6)</summary>

- [independent_replay_20261004.json](independent_replay_20261004.json)
- [literal_weight_v2_20260928.json](literal_weight_v2_20260928.json)
- [replay_dose_20260928.json](replay_dose_20260928.json)
- [replay_dose_20260928_v2.json](replay_dose_20260928_v2.json)
- [replay_lr_20260928.json](replay_lr_20260928.json)
- [replay_pilot_20260927.json](replay_pilot_20260927.json)

</details>

<details>
<summary>Error spans, prefixes and numerical precision (9)</summary>

- [error_span_anchor_20261009.json](error_span_anchor_20261009.json)
- [error_span_anchor_execution_20261009.json](error_span_anchor_execution_20261009.json)
- [error_token_ul_execution_v2_20261009.json](error_token_ul_execution_v2_20261009.json)
- [error_token_ul_execution_v9_20261009.json](error_token_ul_execution_v9_20261009.json)
- [error_token_ul_v2_20261009.json](error_token_ul_v2_20261009.json)
- [error_token_ul_v9_20261009.json](error_token_ul_v9_20261009.json)
- [final_relation_sft_20261009.json](final_relation_sft_20261009.json)
- [ul_context_refresh_20261009.json](ul_context_refresh_20261009.json)
- [ul_context_refresh_execution_20261009.json](ul_context_refresh_execution_20261009.json)

</details>

<details>
<summary>Preferences, observed errors and training coverage (14)</summary>

- [coverage_accum_20261003.json](coverage_accum_20261003.json)
- [coverage_dpo_20261003.json](coverage_dpo_20261003.json)
- [coverage_dpo_v2_20261003.json](coverage_dpo_v2_20261003.json)
- [deployment_error_dpo_20261008.json](deployment_error_dpo_20261008.json)
- [deployment_priority_20261009.json](deployment_priority_20261009.json)
- [deployment_round2_v2_20261008.json](deployment_round2_v2_20261008.json)
- [deployment_sft_20261008.json](deployment_sft_20261008.json)
- [dpo_retention_20260929.json](dpo_retention_20260929.json)
- [dpo_retention_v2_20260929.json](dpo_retention_v2_20260929.json)
- [error_coverage_20261004.json](error_coverage_20261004.json)
- [error_coverage_low_lr_20261006.json](error_coverage_low_lr_20261006.json)
- [negative_refresh_v2_20261008.json](negative_refresh_v2_20261008.json)
- [semantic_dpo_20260928.json](semantic_dpo_20260928.json)
- [semantic_dpo_v2_20260928.json](semantic_dpo_v2_20260928.json)

</details>

<details>
<summary>GRPO, rewards and scoring models (8)</summary>

- [grpo.proposed.json](grpo.proposed.json)
- [grpo_20260922.json](grpo_20260922.json)
- [grpo_20260922_v2.json](grpo_20260922_v2.json)
- [grpo_20260922_v3.json](grpo_20260922_v3.json)
- [grpo_20260922_v4.json](grpo_20260922_v4.json)
- [grpo_20260922_v5_metricx.json](grpo_20260922_v5_metricx.json)
- [grpo_strong_v2_rank16_20260924.json](grpo_strong_v2_rank16_20260924.json)
- [grpo_strong_v2_rank16_low_lr_20260924.json](grpo_strong_v2_rank16_low_lr_20260924.json)

</details>

<details>
<summary>Supervised tuning, data expansion and hyperparameters (21)</summary>

- [resume_rank16_20260924.json](resume_rank16_20260924.json)
- [sft_ablation_20260922.json](sft_ablation_20260922.json)
- [sft_epochs_20260922.json](sft_epochs_20260922.json)
- [sft_expanded_20260923.json](sft_expanded_20260923.json)
- [sft_expanded_depth32_20260923.json](sft_expanded_depth32_20260923.json)
- [sft_expanded_depth32_20260923_attempt02.json](sft_expanded_depth32_20260923_attempt02.json)
- [sft_expanded_depth32_lore_ui_20260923.json](sft_expanded_depth32_lore_ui_20260923.json)
- [sft_expanded_depth32_lore_ui_rank16_20260923.json](sft_expanded_depth32_lore_ui_rank16_20260923.json)
- [sft_expanded_depth32_rank16_20260923.json](sft_expanded_depth32_rank16_20260923.json)
- [sft_expanded_depth32_rank16_20260923_attempt02.json](sft_expanded_depth32_rank16_20260923_attempt02.json)
- [sft_expanded_lr1e5_20260923.json](sft_expanded_lr1e5_20260923.json)
- [sft_expanded_lr1e5_20260923_attempt02.json](sft_expanded_lr1e5_20260923_attempt02.json)
- [sft_expanded_lr2p5e6_20260923.json](sft_expanded_lr2p5e6_20260923.json)
- [sft_expanded_rank16_20260923.json](sft_expanded_rank16_20260923.json)
- [sft_expanded_rank16_20260923_attempt02.json](sft_expanded_rank16_20260923_attempt02.json)
- [sft_factorial_20260922.json](sft_factorial_20260922.json)
- [sft_luna_selection_20260923.json](sft_luna_selection_20260923.json)
- [sft_luna_selection_proposed_20260923.json](sft_luna_selection_proposed_20260923.json)
- [sft_v2_low_lr_20260924.json](sft_v2_low_lr_20260924.json)
- [sft_v2_rank16_epochs_20260924.json](sft_v2_rank16_epochs_20260924.json)
- [sft_v2_rank32_20260924.json](sft_v2_rank32_20260924.json)

</details>

<details>
<summary>Comparisons, validation and reporting (5)</summary>

- [comparison_arms.json](comparison_arms.json)
- [evaluation.json](evaluation.json)
- [final_evaluation_20260922.json](final_evaluation_20260922.json)
- [final_evaluation_20260922_v2.json](final_evaluation_20260922_v2.json)
- [matrix_completion_20260924.json](matrix_completion_20260924.json)

</details>

<details>
<summary>Data fields and initial proposals (5)</summary>

- [curated_dataset.schema.json](curated_dataset.schema.json)
- [dataset.schema.json](dataset.schema.json)
- [experiment.json](experiment.json)
- [mlx_lora.proposed.yaml](mlx_lora.proposed.yaml)
- [real_project.proposed.json](real_project.proposed.json)

</details>

[Back to the translation study](../README.md)
