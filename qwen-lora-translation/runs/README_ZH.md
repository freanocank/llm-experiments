# 从一次运行追到输入、输出和失败原因

[English](README.md) | 中文 · [游戏翻译微调](../README_ZH.md) / `runs/`

<!-- directory-readme: v1 -->

**从要核对的那批原文开始。** [300 条常规测试](2026-09-27_independent_test300_01/run-manifest.json)和 [100 条挑战测试](2026-10-12_challenge100_01/run-manifest.json)都用了 [Seed44](2026-09-27_metricx_half_lr_seed44_train_01/run-manifest.json)。同一版模型在两套题上的排名相反。

想查某个分数，先到[报告](../reports/README_ZH.md)。想查它来自哪个模型、哪些原文和哪版代码，再按日期和批次名来这里找。保存了 `run-manifest.json` 的批次可以先读这份清单，然后对照 `inputs/` 的配置、`logs/` 的执行记录和 `outputs/` 的结果。部分正文和权重仅存本机。

## 四条复核路径

- **模型是怎么训练的？** [最初的 1,006 步](2026-09-22_sft_01/inputs/config.json)和[种子 44 的训练](2026-09-27_metricx_half_lr_seed44_train_01/run-manifest.json)分属不同阶段。[适配器说明](../adapters/README_ZH.md)串起它们之间的扩充和选点过程。
- **为什么常规测试缺分？** [300 条运行清单](2026-09-27_independent_test300_01/run-manifest.json)保留了各组身份。[长度检查](../reports/independent-test300-20260927/full-text-capacity.json)解释了两组 COMET 缺失的原因。
- **挑战题是否混进过训练数据？** [首次检查](2026-10-12_challenge100_01/inputs/isolation-audit.json)发现一份废弃草稿有 3 条重叠。[修订说明](../configs/challenge100_isolation_amendment_20261012.json)区分了草稿和真正用来训练的文本。[第二次检查](2026-10-12_challenge100_01/inputs/isolation-audit-v2.json)核对了后者。
- **为什么没有术语对照分数？** [11 月的语料预查](2026-11-17_terminology_mix_audit_01/README_ZH.md)找到 133 条含 `claim` 或 `claims` 的文本。排除已用分组并筛查词义后，没有一条满足领地义的评测条件。模型对照仍在计划阶段。

## 按用途查找

<details>
<summary>100 条挑战题及评分复核 (1)</summary>

- [2026-10-12_challenge100_01](2026-10-12_challenge100_01/)

</details>

<details>
<summary>300 条常规测试和独立核对 (1)</summary>

- [2026-09-27_independent_test300_01](2026-09-27_independent_test300_01/)

</details>

<details>
<summary>不同随机种子和 Seed44 的后续试验 (7)</summary>

- [2026-09-27_metricx_half_lr_seed43_smoke_01](2026-09-27_metricx_half_lr_seed43_smoke_01/)
- [2026-09-27_metricx_half_lr_seed43_train_01](2026-09-27_metricx_half_lr_seed43_train_01/)
- [2026-09-27_metricx_half_lr_seed44_smoke_01](2026-09-27_metricx_half_lr_seed44_smoke_01/)
- [2026-09-27_metricx_half_lr_seed44_train_01](2026-09-27_metricx_half_lr_seed44_train_01/)
- [2026-10-14_seed44_half_mix_generation_01](2026-10-14_seed44_half_mix_generation_01/)
- [2026-10-14_seed44_semantic_dpo_01](2026-10-14_seed44_semantic_dpo_01/)
- [2026-10-14_seed44_semantic_generation_01](2026-10-14_seed44_semantic_generation_01/)

</details>

<details>
<summary>术语、变量回放和片段权重 (17)</summary>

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
- [2026-11-17_terminology_mix_audit_01](2026-11-17_terminology_mix_audit_01/README_ZH.md)

</details>

<details>
<summary>错误片段、生成前文与计算精度 (12)</summary>

- [2026-09-22_grpo_precision_audit_01](2026-09-22_grpo_precision_audit_01/README_ZH.md)
- [2026-09-22_grpo_precision_audit_02](2026-09-22_grpo_precision_audit_02/README_ZH.md)
- [2026-09-22_grpo_precision_audit_03](2026-09-22_grpo_precision_audit_03/README_ZH.md)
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
<summary>偏好训练、真实错误和样本覆盖 (28)</summary>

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
<summary>GRPO、奖励函数和评分模型 (32)</summary>

- [2026-09-22_comet_smoke_01](2026-09-22_comet_smoke_01/README_ZH.md)
- [2026-09-22_comet_smoke_02](2026-09-22_comet_smoke_02/README_ZH.md)
- [2026-09-22_comet_smoke_03](2026-09-22_comet_smoke_03/README_ZH.md)
- [2026-09-22_comet_smoke_04](2026-09-22_comet_smoke_04/README_ZH.md)
- [2026-09-22_grpo_c_01](2026-09-22_grpo_c_01/README_ZH.md)
- [2026-09-22_grpo_c_02](2026-09-22_grpo_c_02/README_ZH.md)
- [2026-09-22_grpo_d_01](2026-09-22_grpo_d_01/README_ZH.md)
- [2026-09-22_grpo_d_02](2026-09-22_grpo_d_02/README_ZH.md)
- [2026-09-22_grpo_native_eval_audit_01](2026-09-22_grpo_native_eval_audit_01/README_ZH.md)
- [2026-09-22_grpo_overflow_audit_01](2026-09-22_grpo_overflow_audit_01/README_ZH.md)
- [2026-09-22_grpo_prob_audit_01](2026-09-22_grpo_prob_audit_01/README_ZH.md)
- [2026-09-22_grpo_smoke_01](2026-09-22_grpo_smoke_01/README_ZH.md)
- [2026-09-22_grpo_smoke_02](2026-09-22_grpo_smoke_02/README_ZH.md)
- [2026-09-22_grpo_smoke_c_03](2026-09-22_grpo_smoke_c_03/README_ZH.md)
- [2026-09-22_grpo_smoke_c_04](2026-09-22_grpo_smoke_c_04/README_ZH.md)
- [2026-09-22_grpo_smoke_d_01](2026-09-22_grpo_smoke_d_01/README_ZH.md)
- [2026-09-22_grpo_smoke_d_02](2026-09-22_grpo_smoke_d_02/README_ZH.md)
- [2026-09-22_grpo_smoke_d_03](2026-09-22_grpo_smoke_d_03/README_ZH.md)
- [2026-09-22_grpo_smoke_f_01](2026-09-22_grpo_smoke_f_01/README_ZH.md)
- [2026-09-22_grpo_smoke_f_02](2026-09-22_grpo_smoke_f_02/README_ZH.md)
- [2026-09-22_metricx_grpo_c_01](2026-09-22_metricx_grpo_c_01/README_ZH.md)
- [2026-09-22_metricx_grpo_d_01](2026-09-22_metricx_grpo_d_01/README.md)
- [2026-09-22_metricx_grpo_f_01](2026-09-22_metricx_grpo_f_01/README.md)
- [2026-09-22_metricx_smoke_c_01](2026-09-22_metricx_smoke_c_01/README_ZH.md)
- [2026-09-22_metricx_smoke_d_01](2026-09-22_metricx_smoke_d_01/README.md)
- [2026-09-22_metricx_smoke_f_01](2026-09-22_metricx_smoke_f_01/README.md)
- [2026-09-22_valid_comet_01](2026-09-22_valid_comet_01/README_ZH.md)
- [2026-09-24_metricx_strong_sft_grpo_g_01](2026-09-24_metricx_strong_sft_grpo_g_01/)
- [2026-09-24_metricx_strong_sft_low_lr_01](2026-09-24_metricx_strong_sft_low_lr_01/)
- [2026-09-24_metricx_strong_sft_low_lr_smoke_02](2026-09-24_metricx_strong_sft_low_lr_smoke_02/)
- [2026-09-24_metricx_strong_sft_smoke_g_01](2026-09-24_metricx_strong_sft_smoke_g_01/)
- [2026-09-24_metricx_strong_sft_smoke_g_02](2026-09-24_metricx_strong_sft_smoke_g_02/)

</details>

<details>
<summary>监督微调、数据扩充和参数对照 (23)</summary>

- [2026-09-22_sft_01](2026-09-22_sft_01/README_ZH.md)
- [2026-09-22_sft_epochs_01](2026-09-22_sft_epochs_01/README_ZH.md)
- [2026-09-22_sft_lr5e6_01](2026-09-22_sft_lr5e6_01/README_ZH.md)
- [2026-09-22_sft_rank16_01](2026-09-22_sft_rank16_01/README_ZH.md)
- [2026-09-22_sft_rank16_lr5e6_01](2026-09-22_sft_rank16_lr5e6_01/README_ZH.md)
- [2026-09-22_sft_smoke_01](2026-09-22_sft_smoke_01/README_ZH.md)
- [2026-09-22_sft_smoke_02](2026-09-22_sft_smoke_02/README_ZH.md)
- [2026-09-23_sft_expanded_continue_01](2026-09-23_sft_expanded_continue_01/README_ZH.md)
- [2026-09-23_sft_expanded_depth32_01](2026-09-23_sft_expanded_depth32_01/README.md)
- [2026-09-23_sft_expanded_depth32_02](2026-09-23_sft_expanded_depth32_02/README.md)
- [2026-09-23_sft_expanded_depth32_lore_ui_01](2026-09-23_sft_expanded_depth32_lore_ui_01/README.md)
- [2026-09-23_sft_expanded_depth32_lore_ui_rank16_01](2026-09-23_sft_expanded_depth32_lore_ui_rank16_01/README.md)
- [2026-09-23_sft_expanded_depth32_rank16_02](2026-09-23_sft_expanded_depth32_rank16_02/README.md)
- [2026-09-23_sft_expanded_fresh_01](2026-09-23_sft_expanded_fresh_01/README_ZH.md)
- [2026-09-23_sft_expanded_lr1e5_01](2026-09-23_sft_expanded_lr1e5_01/README.md)
- [2026-09-23_sft_expanded_lr1e5_02](2026-09-23_sft_expanded_lr1e5_02/README.md)
- [2026-09-23_sft_expanded_lr2p5e6_01](2026-09-23_sft_expanded_lr2p5e6_01/README_ZH.md)
- [2026-09-23_sft_expanded_rank16_02](2026-09-23_sft_expanded_rank16_02/README.md)
- [2026-09-23_sft_luna_selection_only_01](2026-09-23_sft_luna_selection_only_01/README.md)
- [2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01](2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01/README.md)
- [2026-09-24_sft_v2_rank16_epochs_01](2026-09-24_sft_v2_rank16_epochs_01/)
- [2026-09-24_sft_v2_rank16_low_lr_01](2026-09-24_sft_v2_rank16_low_lr_01/)
- [2026-09-24_sft_v2_rank32_01](2026-09-24_sft_v2_rank32_01/)

</details>

<details>
<summary>对照设计、验证集与结果整理 (1)</summary>

- [2026-09-24_shared_assets_valid_01](2026-09-24_shared_assets_valid_01/)

</details>

<details>
<summary>其他准备与执行记录 (12)</summary>

- [2026-09-22_valid_ab_01](2026-09-22_valid_ab_01/README_ZH.md)
- [2026-09-22_valid_deepseek_01](2026-09-22_valid_deepseek_01/README_ZH.md)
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

[返回项目首页](../README_ZH.md)
