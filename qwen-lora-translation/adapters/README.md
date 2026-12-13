# Which Qwen checkpoint produced these translations?

English | [中文](README_ZH.md) · [Game translation](../README.md) / `adapters/`

<!-- directory-readme: v1 -->

For **Seed44** on both test sets, open the [configuration at group 500](2026-09-27_metricx_half_lr_seed44_train_01/step-0500/adapter_config.json). Training began from supervised step 6,928. The two numbers refer to different stages.

A LoRA adapter contains the small matrices learned during fine-tuning. To reproduce a translation, you need the adapter weights, the matching Qwen model and the original inputs. Many folders in this checkout contain only `adapter_config.json`, which specifies how the adapter connects to the model.

## Three checkpoints used in the study

- [Initial SFT](2026-09-22_sft_01/README.md) made one pass over 1,006 items and selected step 1,006 for early validation.
- [Expanded SFT](2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01/step-6928/adapter_config.json) selected step 6,928. This was the supervised baseline for both the regular and challenge tests.
- [Seed44](2026-09-27_metricx_half_lr_seed44_train_01/step-0500/adapter_config.json) started from step 6,928. Each group comprised four translations of one source. Of the four checkpoints, the one saved after group 500 had the lowest mean MetricX score on the validation set. Compare the [selection rule](../configs/grpo_half_lr_seed44_20260927.json) with the [recorded result](../reports/grpo-half-lr-seed44-20260927/summary.json).

Folders marked `smoke` document short tests of operations such as updating and reloading weights. The [test configurations](../configs/README.md) identify the checkpoints actually evaluated.

## Browse by purpose

<details>
<summary>Training seeds and Seed44 follow-ups (6)</summary>

- [2026-09-27_metricx_half_lr_seed43_smoke_01](2026-09-27_metricx_half_lr_seed43_smoke_01/)
- [2026-09-27_metricx_half_lr_seed43_train_01](2026-09-27_metricx_half_lr_seed43_train_01/)
- [2026-09-27_metricx_half_lr_seed44_smoke_01](2026-09-27_metricx_half_lr_seed44_smoke_01/)
- [2026-09-27_metricx_half_lr_seed44_train_01](2026-09-27_metricx_half_lr_seed44_train_01/)
- [2026-10-14_seed44_half_mix_01](2026-10-14_seed44_half_mix_01/)
- [2026-10-14_seed44_semantic_dpo_01](2026-10-14_seed44_semantic_dpo_01/)

</details>

<details>
<summary>Terminology, replay and span weighting (11)</summary>

- [2026-09-27_sft_replay_random_matched_01](2026-09-27_sft_replay_random_matched_01/)
- [2026-09-27_sft_replay_targeted_01](2026-09-27_sft_replay_targeted_01/)
- [2026-09-28_literal_weight_uniform_01](2026-09-28_literal_weight_uniform_01/)
- [2026-09-28_literal_weight_weighted_01](2026-09-28_literal_weight_weighted_01/)
- [2026-09-28_replay_dose_random_matched_reconstruct_02](2026-09-28_replay_dose_random_matched_reconstruct_02/)
- [2026-09-28_replay_dose_targeted_reconstruct_02](2026-09-28_replay_dose_targeted_reconstruct_02/)
- [2026-09-28_sft_replay_half_lr_random_matched_01](2026-09-28_sft_replay_half_lr_random_matched_01/)
- [2026-09-28_sft_replay_half_lr_targeted_01](2026-09-28_sft_replay_half_lr_targeted_01/)
- [2026-09-29_dpo_control_replay_01](2026-09-29_dpo_control_replay_01/)
- [2026-10-04_independent_replay_control_01](2026-10-04_independent_replay_control_01/)
- [2026-10-04_independent_replay_mixed_01](2026-10-04_independent_replay_mixed_01/)

</details>

<details>
<summary>Error spans, prefixes and numerical precision (4)</summary>

- [2026-10-09_error_span_anchor_dpo_01](2026-10-09_error_span_anchor_dpo_01/)
- [2026-10-09_error_token_ul_dpo_v9_01](2026-10-09_error_token_ul_dpo_v9_01/)
- [2026-10-09_final_relation_sft_01](2026-10-09_final_relation_sft_01/)
- [2026-10-09_ul_context_refresh_dpo_01](2026-10-09_ul_context_refresh_dpo_01/)

</details>

<details>
<summary>Preferences, observed errors and training coverage (14)</summary>

- [2026-09-28_semantic_dpo_02](2026-09-28_semantic_dpo_02/)
- [2026-09-28_semantic_sft_02](2026-09-28_semantic_sft_02/)
- [2026-09-29_dpo_retention_02](2026-09-29_dpo_retention_02/)
- [2026-10-03_coverage_accum_dpo_01](2026-10-03_coverage_accum_dpo_01/)
- [2026-10-03_coverage_accum_sft_01](2026-10-03_coverage_accum_sft_01/)
- [2026-10-03_coverage_dpo_02](2026-10-03_coverage_dpo_02/)
- [2026-10-03_coverage_sft_02](2026-10-03_coverage_sft_02/)
- [2026-10-04_error_coverage_dpo_01](2026-10-04_error_coverage_dpo_01/)
- [2026-10-06_error_coverage_low_lr_dpo_01](2026-10-06_error_coverage_low_lr_dpo_01/)
- [2026-10-08_deployment_error_dpo_01](2026-10-08_deployment_error_dpo_01/)
- [2026-10-08_deployment_round2_dpo_v2_01](2026-10-08_deployment_round2_dpo_v2_01/)
- [2026-10-08_deployment_sft_01](2026-10-08_deployment_sft_01/)
- [2026-10-08_negative_refresh_dpo_v2_01](2026-10-08_negative_refresh_dpo_v2_01/)
- [2026-10-09_deployment_priority_dpo_01](2026-10-09_deployment_priority_dpo_01/)

</details>

<details>
<summary>GRPO, rewards and scoring models (23)</summary>

- [2026-09-22_grpo_c_01](2026-09-22_grpo_c_01/README.md)
- [2026-09-22_grpo_c_02](2026-09-22_grpo_c_02/README.md)
- [2026-09-22_grpo_d_01](2026-09-22_grpo_d_01/README.md)
- [2026-09-22_grpo_d_02](2026-09-22_grpo_d_02/README.md)
- [2026-09-22_grpo_smoke_01](2026-09-22_grpo_smoke_01/README.md)
- [2026-09-22_grpo_smoke_02](2026-09-22_grpo_smoke_02/README.md)
- [2026-09-22_grpo_smoke_c_03](2026-09-22_grpo_smoke_c_03/README.md)
- [2026-09-22_grpo_smoke_c_04](2026-09-22_grpo_smoke_c_04/README.md)
- [2026-09-22_grpo_smoke_d_01](2026-09-22_grpo_smoke_d_01/README.md)
- [2026-09-22_grpo_smoke_d_02](2026-09-22_grpo_smoke_d_02/README.md)
- [2026-09-22_grpo_smoke_d_03](2026-09-22_grpo_smoke_d_03/README.md)
- [2026-09-22_grpo_smoke_f_01](2026-09-22_grpo_smoke_f_01/README.md)
- [2026-09-22_grpo_smoke_f_02](2026-09-22_grpo_smoke_f_02/README.md)
- [2026-09-22_metricx_grpo_c_01](2026-09-22_metricx_grpo_c_01/README.md)
- [2026-09-22_metricx_grpo_d_01](2026-09-22_metricx_grpo_d_01/)
- [2026-09-22_metricx_grpo_f_01](2026-09-22_metricx_grpo_f_01/)
- [2026-09-22_metricx_smoke_c_01](2026-09-22_metricx_smoke_c_01/README.md)
- [2026-09-22_metricx_smoke_d_01](2026-09-22_metricx_smoke_d_01/)
- [2026-09-22_metricx_smoke_f_01](2026-09-22_metricx_smoke_f_01/)
- [2026-09-24_metricx_strong_sft_grpo_g_01](2026-09-24_metricx_strong_sft_grpo_g_01/)
- [2026-09-24_metricx_strong_sft_low_lr_01](2026-09-24_metricx_strong_sft_low_lr_01/)
- [2026-09-24_metricx_strong_sft_low_lr_smoke_02](2026-09-24_metricx_strong_sft_low_lr_smoke_02/)
- [2026-09-24_metricx_strong_sft_smoke_g_02](2026-09-24_metricx_strong_sft_smoke_g_02/)

</details>

<details>
<summary>Supervised tuning, data expansion and hyperparameters (21)</summary>

- [2026-09-22_sft_01](2026-09-22_sft_01/README.md)
- [2026-09-22_sft_epochs_01](2026-09-22_sft_epochs_01/README.md)
- [2026-09-22_sft_lr5e6_01](2026-09-22_sft_lr5e6_01/README.md)
- [2026-09-22_sft_rank16_01](2026-09-22_sft_rank16_01/README.md)
- [2026-09-22_sft_rank16_lr5e6_01](2026-09-22_sft_rank16_lr5e6_01/README.md)
- [2026-09-22_sft_smoke_01](2026-09-22_sft_smoke_01/README.md)
- [2026-09-22_sft_smoke_02](2026-09-22_sft_smoke_02/README.md)
- [2026-09-23_sft_expanded_continue_01](2026-09-23_sft_expanded_continue_01/)
- [2026-09-23_sft_expanded_depth32_02](2026-09-23_sft_expanded_depth32_02/)
- [2026-09-23_sft_expanded_depth32_lore_ui_01](2026-09-23_sft_expanded_depth32_lore_ui_01/)
- [2026-09-23_sft_expanded_depth32_lore_ui_rank16_01](2026-09-23_sft_expanded_depth32_lore_ui_rank16_01/)
- [2026-09-23_sft_expanded_depth32_rank16_02](2026-09-23_sft_expanded_depth32_rank16_02/)
- [2026-09-23_sft_expanded_fresh_01](2026-09-23_sft_expanded_fresh_01/README.md)
- [2026-09-23_sft_expanded_lr1e5_02](2026-09-23_sft_expanded_lr1e5_02/)
- [2026-09-23_sft_expanded_lr2p5e6_01](2026-09-23_sft_expanded_lr2p5e6_01/)
- [2026-09-23_sft_expanded_rank16_02](2026-09-23_sft_expanded_rank16_02/)
- [2026-09-23_sft_luna_selection_only_01](2026-09-23_sft_luna_selection_only_01/)
- [2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01](2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01/)
- [2026-09-24_sft_v2_rank16_epochs_01](2026-09-24_sft_v2_rank16_epochs_01/)
- [2026-09-24_sft_v2_rank16_low_lr_01](2026-09-24_sft_v2_rank16_low_lr_01/)
- [2026-09-24_sft_v2_rank32_01](2026-09-24_sft_v2_rank32_01/)

</details>

[Back to the translation study](../README.md)
