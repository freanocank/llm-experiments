# Tracing a run to its inputs, outputs and failures

English | [中文](README_ZH.md) · [Game translation](../README.md) / `runs/`

<!-- directory-readme: v1 -->

**Start with the test set.** The [300 regular items](2026-09-27_independent_test300_01/run-manifest.json) and [100 challenge items](2026-10-12_challenge100_01/run-manifest.json) used the same [Seed44 checkpoint](2026-09-27_metricx_half_lr_seed44_train_01/run-manifest.json). Its ranking against DeepSeek reversed between tests.

To trace a score in the [reports](../reports/README.md), look up the run by date and ID. Where available, `run-manifest.json` identifies the model, source items and code. The accompanying folders contain settings (`inputs/`), execution logs (`logs/`) and results (`outputs/`). Some texts and model weights remain local.

## Training history and test coverage

- **Which model was trained?** The [initial 1,006 steps](2026-09-22_sft_01/inputs/config.json) and [seed 44 training](2026-09-27_metricx_half_lr_seed44_train_01/run-manifest.json) belong to different stages. The [adapter guide](../adapters/README.md) traces the intervening expansion and checkpoint selection.
- **Why are regular test scores missing?** The [300-item run](2026-09-27_independent_test300_01/run-manifest.json) identifies the systems. The [length audit](../reports/independent-test300-20260927/full-text-capacity.json) explains the two missing COMET means.
- **Did training include challenge items?** The [first check](2026-10-12_challenge100_01/inputs/isolation-audit.json) found three overlaps with an abandoned draft. The [amendment](../configs/challenge100_isolation_amendment_20261012.json) separated drafts from actual training data. The [second check](2026-10-12_challenge100_01/inputs/isolation-audit-v2.json) found no overlap with the data used for training.
- **Why are there no terminology scores?** [November’s audit](2026-11-17_terminology_mix_audit_01/README.md) found 133 texts with `claim` or `claims`. After excluding previously used groups and checking meaning, none qualified for the territorial sense. A model comparison is still a proposal.

## Browse by purpose

<details>
<summary>100-item challenge and score checks (1)</summary>

- [2026-10-12_challenge100_01](2026-10-12_challenge100_01/)

</details>

<details>
<summary>300-item regular test and verification (1)</summary>

- [2026-09-27_independent_test300_01](2026-09-27_independent_test300_01/)

</details>

<details>
<summary>Training seeds and Seed44 follow-ups (7)</summary>

- [2026-09-27_metricx_half_lr_seed43_smoke_01](2026-09-27_metricx_half_lr_seed43_smoke_01/)
- [2026-09-27_metricx_half_lr_seed43_train_01](2026-09-27_metricx_half_lr_seed43_train_01/)
- [2026-09-27_metricx_half_lr_seed44_smoke_01](2026-09-27_metricx_half_lr_seed44_smoke_01/)
- [2026-09-27_metricx_half_lr_seed44_train_01](2026-09-27_metricx_half_lr_seed44_train_01/)
- [2026-10-14_seed44_half_mix_generation_01](2026-10-14_seed44_half_mix_generation_01/)
- [2026-10-14_seed44_semantic_dpo_01](2026-10-14_seed44_semantic_dpo_01/)
- [2026-10-14_seed44_semantic_generation_01](2026-10-14_seed44_semantic_generation_01/)

</details>

<details>
<summary>Terminology, replay and span weighting (17)</summary>

- [2026-09-27_sft_replay_random_matched_01](2026-09-27_sft_replay_random_matched_01/)
- [2026-09-27_sft_replay_targeted_01](2026-09-27_sft_replay_targeted_01/)
- [2026-09-28_literal_weight_generation_01](2026-09-28_literal_weight_generation_01/)
- [2026-09-28_literal_weight_uniform_01](2026-09-28_literal_weight_uniform_01/)
- [2026-09-28_literal_weight_weighted_01](2026-09-28_literal_weight_weighted_01/)
- [2026-09-28_replay_dose_generation_02](2026-09-28_replay_dose_generation_02/)
- [2026-09-28_replay_dose_random_matched_reconstruct_01](2026-09-28_replay_dose_random_matched_reconstruct_01/)
- [2026-09-28_replay_dose_random_matched_reconstruct_02](2026-09-28_replay_dose_random_matched_reconstruct_02/)
- [2026-09-28_replay_dose_targeted_reconstruct_02](2026-09-28_replay_dose_targeted_reconstruct_02/)
- [2026-09-28_replay_lr_generation_01](2026-09-28_replay_lr_generation_01/)
- [2026-09-28_sft_replay_half_lr_random_matched_01](2026-09-28_sft_replay_half_lr_random_matched_01/)
- [2026-09-28_sft_replay_half_lr_targeted_01](2026-09-28_sft_replay_half_lr_targeted_01/)
- [2026-09-29_dpo_control_replay_01](2026-09-29_dpo_control_replay_01/)
- [2026-10-04_independent_replay_control_01](2026-10-04_independent_replay_control_01/)
- [2026-10-04_independent_replay_generation_01](2026-10-04_independent_replay_generation_01/)
- [2026-10-04_independent_replay_mixed_01](2026-10-04_independent_replay_mixed_01/)
- [2026-11-17_terminology_mix_audit_01](2026-11-17_terminology_mix_audit_01/README.md)

</details>

<details>
<summary>Error spans, prefixes and numerical precision (12)</summary>

- [2026-09-22_grpo_precision_audit_01](2026-09-22_grpo_precision_audit_01/README.md)
- [2026-09-22_grpo_precision_audit_02](2026-09-22_grpo_precision_audit_02/README.md)
- [2026-09-22_grpo_precision_audit_03](2026-09-22_grpo_precision_audit_03/README.md)
- [2026-10-09_error_span_anchor_dpo_01](2026-10-09_error_span_anchor_dpo_01/)
- [2026-10-09_error_span_anchor_generation_01](2026-10-09_error_span_anchor_generation_01/)
- [2026-10-09_error_token_ul_dpo_v2_01](2026-10-09_error_token_ul_dpo_v2_01/)
- [2026-10-09_error_token_ul_dpo_v9_01](2026-10-09_error_token_ul_dpo_v9_01/)
- [2026-10-09_error_token_ul_generation_v9_01](2026-10-09_error_token_ul_generation_v9_01/)
- [2026-10-09_final_relation_generation_01](2026-10-09_final_relation_generation_01/)
- [2026-10-09_final_relation_sft_01](2026-10-09_final_relation_sft_01/)
- [2026-10-09_ul_context_refresh_dpo_01](2026-10-09_ul_context_refresh_dpo_01/)
- [2026-10-09_ul_context_refresh_generation_01](2026-10-09_ul_context_refresh_generation_01/)

</details>

<details>
<summary>Preferences, observed errors and training coverage (28)</summary>

- [2026-09-28_semantic_dpo_02](2026-09-28_semantic_dpo_02/)
- [2026-09-28_semantic_dpo_generation_02](2026-09-28_semantic_dpo_generation_02/)
- [2026-09-28_semantic_sft_01](2026-09-28_semantic_sft_01/)
- [2026-09-28_semantic_sft_02](2026-09-28_semantic_sft_02/)
- [2026-09-29_dpo_retention_01](2026-09-29_dpo_retention_01/)
- [2026-09-29_dpo_retention_02](2026-09-29_dpo_retention_02/)
- [2026-09-29_dpo_retention_generation_02](2026-09-29_dpo_retention_generation_02/)
- [2026-10-03_coverage_accum_dpo_01](2026-10-03_coverage_accum_dpo_01/)
- [2026-10-03_coverage_accum_generation_01](2026-10-03_coverage_accum_generation_01/)
- [2026-10-03_coverage_accum_sft_01](2026-10-03_coverage_accum_sft_01/)
- [2026-10-03_coverage_dpo_02](2026-10-03_coverage_dpo_02/)
- [2026-10-03_coverage_dpo_generation_02](2026-10-03_coverage_dpo_generation_02/)
- [2026-10-03_coverage_sft_01](2026-10-03_coverage_sft_01/)
- [2026-10-03_coverage_sft_02](2026-10-03_coverage_sft_02/)
- [2026-10-04_error_coverage_dpo_01](2026-10-04_error_coverage_dpo_01/)
- [2026-10-04_error_coverage_generation_01](2026-10-04_error_coverage_generation_01/)
- [2026-10-06_error_coverage_low_lr_dpo_01](2026-10-06_error_coverage_low_lr_dpo_01/)
- [2026-10-06_error_coverage_low_lr_generation_01](2026-10-06_error_coverage_low_lr_generation_01/)
- [2026-10-08_deployment_error_dpo_01](2026-10-08_deployment_error_dpo_01/)
- [2026-10-08_deployment_error_generation_01](2026-10-08_deployment_error_generation_01/)
- [2026-10-08_deployment_round2_dpo_v2_01](2026-10-08_deployment_round2_dpo_v2_01/)
- [2026-10-08_deployment_round2_generation_v2_01](2026-10-08_deployment_round2_generation_v2_01/)
- [2026-10-08_deployment_sft_01](2026-10-08_deployment_sft_01/)
- [2026-10-08_deployment_sft_generation_01](2026-10-08_deployment_sft_generation_01/)
- [2026-10-08_negative_refresh_dpo_v2_01](2026-10-08_negative_refresh_dpo_v2_01/)
- [2026-10-08_negative_refresh_generation_v2_01](2026-10-08_negative_refresh_generation_v2_01/)
- [2026-10-09_deployment_priority_dpo_01](2026-10-09_deployment_priority_dpo_01/)
- [2026-10-09_deployment_priority_generation_01](2026-10-09_deployment_priority_generation_01/)

</details>

<details>
<summary>GRPO, rewards and scoring models (32)</summary>

- [2026-09-22_comet_smoke_01](2026-09-22_comet_smoke_01/README.md)
- [2026-09-22_comet_smoke_02](2026-09-22_comet_smoke_02/README.md)
- [2026-09-22_comet_smoke_03](2026-09-22_comet_smoke_03/README.md)
- [2026-09-22_comet_smoke_04](2026-09-22_comet_smoke_04/README.md)
- [2026-09-22_grpo_c_01](2026-09-22_grpo_c_01/README.md)
- [2026-09-22_grpo_c_02](2026-09-22_grpo_c_02/README.md)
- [2026-09-22_grpo_d_01](2026-09-22_grpo_d_01/README.md)
- [2026-09-22_grpo_d_02](2026-09-22_grpo_d_02/README.md)
- [2026-09-22_grpo_native_eval_audit_01](2026-09-22_grpo_native_eval_audit_01/README.md)
- [2026-09-22_grpo_overflow_audit_01](2026-09-22_grpo_overflow_audit_01/README.md)
- [2026-09-22_grpo_prob_audit_01](2026-09-22_grpo_prob_audit_01/README.md)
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
- [2026-09-22_metricx_grpo_d_01](2026-09-22_metricx_grpo_d_01/README.md)
- [2026-09-22_metricx_grpo_f_01](2026-09-22_metricx_grpo_f_01/README.md)
- [2026-09-22_metricx_smoke_c_01](2026-09-22_metricx_smoke_c_01/README.md)
- [2026-09-22_metricx_smoke_d_01](2026-09-22_metricx_smoke_d_01/README.md)
- [2026-09-22_metricx_smoke_f_01](2026-09-22_metricx_smoke_f_01/README.md)
- [2026-09-22_valid_comet_01](2026-09-22_valid_comet_01/README.md)
- [2026-09-24_metricx_strong_sft_grpo_g_01](2026-09-24_metricx_strong_sft_grpo_g_01/)
- [2026-09-24_metricx_strong_sft_low_lr_01](2026-09-24_metricx_strong_sft_low_lr_01/)
- [2026-09-24_metricx_strong_sft_low_lr_smoke_02](2026-09-24_metricx_strong_sft_low_lr_smoke_02/)
- [2026-09-24_metricx_strong_sft_smoke_g_01](2026-09-24_metricx_strong_sft_smoke_g_01/)
- [2026-09-24_metricx_strong_sft_smoke_g_02](2026-09-24_metricx_strong_sft_smoke_g_02/)

</details>

<details>
<summary>Supervised tuning, data expansion and hyperparameters (23)</summary>

- [2026-09-22_sft_01](2026-09-22_sft_01/README.md)
- [2026-09-22_sft_epochs_01](2026-09-22_sft_epochs_01/README.md)
- [2026-09-22_sft_lr5e6_01](2026-09-22_sft_lr5e6_01/README.md)
- [2026-09-22_sft_rank16_01](2026-09-22_sft_rank16_01/README.md)
- [2026-09-22_sft_rank16_lr5e6_01](2026-09-22_sft_rank16_lr5e6_01/README.md)
- [2026-09-22_sft_smoke_01](2026-09-22_sft_smoke_01/README.md)
- [2026-09-22_sft_smoke_02](2026-09-22_sft_smoke_02/README.md)
- [2026-09-23_sft_expanded_continue_01](2026-09-23_sft_expanded_continue_01/README.md)
- [2026-09-23_sft_expanded_depth32_01](2026-09-23_sft_expanded_depth32_01/README.md)
- [2026-09-23_sft_expanded_depth32_02](2026-09-23_sft_expanded_depth32_02/README.md)
- [2026-09-23_sft_expanded_depth32_lore_ui_01](2026-09-23_sft_expanded_depth32_lore_ui_01/README.md)
- [2026-09-23_sft_expanded_depth32_lore_ui_rank16_01](2026-09-23_sft_expanded_depth32_lore_ui_rank16_01/README.md)
- [2026-09-23_sft_expanded_depth32_rank16_02](2026-09-23_sft_expanded_depth32_rank16_02/README.md)
- [2026-09-23_sft_expanded_fresh_01](2026-09-23_sft_expanded_fresh_01/README.md)
- [2026-09-23_sft_expanded_lr1e5_01](2026-09-23_sft_expanded_lr1e5_01/README.md)
- [2026-09-23_sft_expanded_lr1e5_02](2026-09-23_sft_expanded_lr1e5_02/README.md)
- [2026-09-23_sft_expanded_lr2p5e6_01](2026-09-23_sft_expanded_lr2p5e6_01/README.md)
- [2026-09-23_sft_expanded_rank16_02](2026-09-23_sft_expanded_rank16_02/README.md)
- [2026-09-23_sft_luna_selection_only_01](2026-09-23_sft_luna_selection_only_01/README.md)
- [2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01](2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01/README.md)
- [2026-09-24_sft_v2_rank16_epochs_01](2026-09-24_sft_v2_rank16_epochs_01/)
- [2026-09-24_sft_v2_rank16_low_lr_01](2026-09-24_sft_v2_rank16_low_lr_01/)
- [2026-09-24_sft_v2_rank32_01](2026-09-24_sft_v2_rank32_01/)

</details>

<details>
<summary>Comparisons, validation and reporting (1)</summary>

- [2026-09-24_shared_assets_valid_01](2026-09-24_shared_assets_valid_01/)

</details>

<details>
<summary>Other preparation and execution records (12)</summary>

- [2026-09-22_valid_ab_01](2026-09-22_valid_ab_01/README.md)
- [2026-09-22_valid_deepseek_01](2026-09-22_valid_deepseek_01/README.md)
- [2026-09-23_valid_deepseek_repeat_01](2026-09-23_valid_deepseek_repeat_01/README.md)
- [2026-09-23_valid_deepseek_repeat_02](2026-09-23_valid_deepseek_repeat_02/README.md)
- [2026-09-23_valid_deepseek_repeat_03](2026-09-23_valid_deepseek_repeat_03/README.md)
- [2026-09-23_valid_deepseek_repeat_04](2026-09-23_valid_deepseek_repeat_04/README.md)
- [2026-09-23_valid_deepseek_repeat_05](2026-09-23_valid_deepseek_repeat_05/README.md)
- [2026-09-23_valid_deepseek_repeat_06](2026-09-23_valid_deepseek_repeat_06/README.md)
- [2026-09-23_valid_deepseek_repeat_07](2026-09-23_valid_deepseek_repeat_07/README.md)
- [2026-09-23_valid_deepseek_repeat_08](2026-09-23_valid_deepseek_repeat_08/README.md)
- [2026-09-23_valid_deepseek_repeat_09](2026-09-23_valid_deepseek_repeat_09/README.md)
- [2026-09-23_valid_deepseek_repeat_10](2026-09-23_valid_deepseek_repeat_10/README.md)

</details>

[Back to the translation study](../README.md)
