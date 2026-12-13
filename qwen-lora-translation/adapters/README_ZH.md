# 沿着训练记录找到对应的模型

[English](README.md) | 中文 · [游戏翻译微调](../README_ZH.md) / `adapters/`

<!-- directory-readme: v1 -->

要找两套测试里的 **Seed44**，直接看[第 500 组的配置](2026-09-27_metricx_half_lr_seed44_train_01/step-0500/adapter_config.json)。它从监督微调的第 6,928 步接着训练，两个数字指的是不同阶段。

LoRA 只保存微调时新增的小矩阵。要还原某次翻译，还需要对应的千问底座、这些矩阵的实际权重和当时的输入。公开目录中常常只能看到 `adapter_config.json`，它说明矩阵如何接入模型，无法代替权重文件。

## 三个容易混淆的保存点

- [首轮监督微调](2026-09-22_sft_01/README_ZH.md)用 1,006 条数据训练了一遍，选中第 1,006 步。这一版用于早期验证。
- [扩充后的监督微调](2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01/step-6928/adapter_config.json)选中第 6,928 步。这是后续两套测试中“仅监督微调”的版本。
- [Seed44](2026-09-27_metricx_half_lr_seed44_train_01/step-0500/adapter_config.json)从上述第 6,928 步继续训练。每条原文生成四种译法，算一组，按组更新。四次保存后，验证结果选中了第 500 组。[选取规则](../configs/grpo_half_lr_seed44_20260927.json)和[记录](../reports/grpo-half-lr-seed44-20260927/summary.json)可以相互核对。

目录名带 `smoke` 的是短测试，用来确认程序能更新参数或重载模型。查看某一步是否真正用于评测，请查[测试配置](../configs/README_ZH.md)。

## 按用途查找

<details>
<summary>不同随机种子和 Seed44 的后续试验 (6)</summary>

- [2026-09-27_metricx_half_lr_seed43_smoke_01](2026-09-27_metricx_half_lr_seed43_smoke_01/)
- [2026-09-27_metricx_half_lr_seed43_train_01](2026-09-27_metricx_half_lr_seed43_train_01/)
- [2026-09-27_metricx_half_lr_seed44_smoke_01](2026-09-27_metricx_half_lr_seed44_smoke_01/)
- [2026-09-27_metricx_half_lr_seed44_train_01](2026-09-27_metricx_half_lr_seed44_train_01/)
- [2026-10-14_seed44_half_mix_01](2026-10-14_seed44_half_mix_01/)
- [2026-10-14_seed44_semantic_dpo_01](2026-10-14_seed44_semantic_dpo_01/)

</details>

<details>
<summary>术语、变量回放和片段权重 (11)</summary>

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
<summary>错误片段、生成前文与计算精度 (4)</summary>

- [2026-10-09_error_span_anchor_dpo_01](2026-10-09_error_span_anchor_dpo_01/)
- [2026-10-09_error_token_ul_dpo_v9_01](2026-10-09_error_token_ul_dpo_v9_01/)
- [2026-10-09_final_relation_sft_01](2026-10-09_final_relation_sft_01/)
- [2026-10-09_ul_context_refresh_dpo_01](2026-10-09_ul_context_refresh_dpo_01/)

</details>

<details>
<summary>偏好训练、真实错误和样本覆盖 (14)</summary>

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
<summary>GRPO、奖励函数和评分模型 (23)</summary>

- [2026-09-22_grpo_c_01](2026-09-22_grpo_c_01/README_ZH.md)
- [2026-09-22_grpo_c_02](2026-09-22_grpo_c_02/README_ZH.md)
- [2026-09-22_grpo_d_01](2026-09-22_grpo_d_01/README_ZH.md)
- [2026-09-22_grpo_d_02](2026-09-22_grpo_d_02/README_ZH.md)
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
- [2026-09-22_metricx_grpo_d_01](2026-09-22_metricx_grpo_d_01/)
- [2026-09-22_metricx_grpo_f_01](2026-09-22_metricx_grpo_f_01/)
- [2026-09-22_metricx_smoke_c_01](2026-09-22_metricx_smoke_c_01/README_ZH.md)
- [2026-09-22_metricx_smoke_d_01](2026-09-22_metricx_smoke_d_01/)
- [2026-09-22_metricx_smoke_f_01](2026-09-22_metricx_smoke_f_01/)
- [2026-09-24_metricx_strong_sft_grpo_g_01](2026-09-24_metricx_strong_sft_grpo_g_01/)
- [2026-09-24_metricx_strong_sft_low_lr_01](2026-09-24_metricx_strong_sft_low_lr_01/)
- [2026-09-24_metricx_strong_sft_low_lr_smoke_02](2026-09-24_metricx_strong_sft_low_lr_smoke_02/)
- [2026-09-24_metricx_strong_sft_smoke_g_02](2026-09-24_metricx_strong_sft_smoke_g_02/)

</details>

<details>
<summary>监督微调、数据扩充和参数对照 (21)</summary>

- [2026-09-22_sft_01](2026-09-22_sft_01/README_ZH.md)
- [2026-09-22_sft_epochs_01](2026-09-22_sft_epochs_01/README_ZH.md)
- [2026-09-22_sft_lr5e6_01](2026-09-22_sft_lr5e6_01/README_ZH.md)
- [2026-09-22_sft_rank16_01](2026-09-22_sft_rank16_01/README_ZH.md)
- [2026-09-22_sft_rank16_lr5e6_01](2026-09-22_sft_rank16_lr5e6_01/README_ZH.md)
- [2026-09-22_sft_smoke_01](2026-09-22_sft_smoke_01/README_ZH.md)
- [2026-09-22_sft_smoke_02](2026-09-22_sft_smoke_02/README_ZH.md)
- [2026-09-23_sft_expanded_continue_01](2026-09-23_sft_expanded_continue_01/)
- [2026-09-23_sft_expanded_depth32_02](2026-09-23_sft_expanded_depth32_02/)
- [2026-09-23_sft_expanded_depth32_lore_ui_01](2026-09-23_sft_expanded_depth32_lore_ui_01/)
- [2026-09-23_sft_expanded_depth32_lore_ui_rank16_01](2026-09-23_sft_expanded_depth32_lore_ui_rank16_01/)
- [2026-09-23_sft_expanded_depth32_rank16_02](2026-09-23_sft_expanded_depth32_rank16_02/)
- [2026-09-23_sft_expanded_fresh_01](2026-09-23_sft_expanded_fresh_01/README_ZH.md)
- [2026-09-23_sft_expanded_lr1e5_02](2026-09-23_sft_expanded_lr1e5_02/)
- [2026-09-23_sft_expanded_lr2p5e6_01](2026-09-23_sft_expanded_lr2p5e6_01/)
- [2026-09-23_sft_expanded_rank16_02](2026-09-23_sft_expanded_rank16_02/)
- [2026-09-23_sft_luna_selection_only_01](2026-09-23_sft_luna_selection_only_01/)
- [2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01](2026-09-24_sft_expanded_depth32_lore_ui_rank16_resume_01/)
- [2026-09-24_sft_v2_rank16_epochs_01](2026-09-24_sft_v2_rank16_epochs_01/)
- [2026-09-24_sft_v2_rank16_low_lr_01](2026-09-24_sft_v2_rank16_low_lr_01/)
- [2026-09-24_sft_v2_rank32_01](2026-09-24_sft_v2_rank32_01/)

</details>

[返回项目首页](../README_ZH.md)
