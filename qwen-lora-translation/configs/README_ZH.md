# 怎样找到实际使用的参数？

[English](README.md) | 中文 · [游戏翻译微调](../README_ZH.md) / `configs/`

<!-- directory-readme: v1 -->

同一实验常有草稿、失败后的修订版和正式运行三份设置。配置文件写的是当时打算怎么做。核对一条具体结果时，先从[批次清单](../runs/README_ZH.md)确认实际读取的版本。举例来说，首轮 SFT 的[输入配置](../runs/2026-09-22_sft_01/inputs/config.json)和 [MLX-LM 草案](mlx_lora.proposed.yaml)采用的工具就不同。

| 要核对的问题 | 先看哪里 |
|---|---|
| 六个系统如何分配项目资料？ | [原始对照设计](comparison_arms.json)记录了两种输入条件。它的状态字段反映当时进度。 |
| Seed44 从哪个模型开始训练？ | [种子 44 的 GRPO 配置](grpo_half_lr_seed44_20260927.json)记录了监督微调第 6,928 步、随机种子、学习率和选点规则。 |
| 300 条测试为什么要保留三个种子？ | [常规测试协议](independent_test300_20260927.json)规定比较对象及超长输出的处理。 |
| 100 条难题如何排除数据重叠？ | 对照[挑战集协议](challenge100_20261012.json)、[隔离检查修订](challenge100_isolation_amendment_20261012.json)和 [API 运行条件](challenge100_api_20261012.json)。 |
| 后来有没有重新训练？ | [偏好训练](seed44_semantic_20261014.json)更新了参数。[两套 LoRA 参数各取一半](seed44_half_mix_20261014.json)没有再做梯度更新。 |

## 按用途查找

<details>
<summary>100 条挑战题及评分复核 (3)</summary>

- [challenge100_20261012.json](challenge100_20261012.json)
- [challenge100_api_20261012.json](challenge100_api_20261012.json)
- [challenge100_isolation_amendment_20261012.json](challenge100_isolation_amendment_20261012.json)

</details>

<details>
<summary>300 条常规测试和独立核对 (2)</summary>

- [independent_confirmation_candidates_20260927.json](independent_confirmation_candidates_20260927.json)
- [independent_test300_20260927.json](independent_test300_20260927.json)

</details>

<details>
<summary>不同随机种子和 Seed44 的后续试验 (4)</summary>

- [grpo_half_lr_seed43_20260927.json](grpo_half_lr_seed43_20260927.json)
- [grpo_half_lr_seed44_20260927.json](grpo_half_lr_seed44_20260927.json)
- [seed44_half_mix_20261014.json](seed44_half_mix_20261014.json)
- [seed44_semantic_20261014.json](seed44_semantic_20261014.json)

</details>

<details>
<summary>术语、变量回放和片段权重 (6)</summary>

- [independent_replay_20261004.json](independent_replay_20261004.json)
- [literal_weight_v2_20260928.json](literal_weight_v2_20260928.json)
- [replay_dose_20260928.json](replay_dose_20260928.json)
- [replay_dose_20260928_v2.json](replay_dose_20260928_v2.json)
- [replay_lr_20260928.json](replay_lr_20260928.json)
- [replay_pilot_20260927.json](replay_pilot_20260927.json)

</details>

<details>
<summary>错误片段、生成前文与计算精度 (9)</summary>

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
<summary>偏好训练、真实错误和样本覆盖 (14)</summary>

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
<summary>GRPO、奖励函数和评分模型 (8)</summary>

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
<summary>监督微调、数据扩充和参数对照 (21)</summary>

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
<summary>对照设计、验证集与结果整理 (5)</summary>

- [comparison_arms.json](comparison_arms.json)
- [evaluation.json](evaluation.json)
- [final_evaluation_20260922.json](final_evaluation_20260922.json)
- [final_evaluation_20260922_v2.json](final_evaluation_20260922_v2.json)
- [matrix_completion_20260924.json](matrix_completion_20260924.json)

</details>

<details>
<summary>数据字段与早期方案 (5)</summary>

- [curated_dataset.schema.json](curated_dataset.schema.json)
- [dataset.schema.json](dataset.schema.json)
- [experiment.json](experiment.json)
- [mlx_lora.proposed.yaml](mlx_lora.proposed.yaml)
- [real_project.proposed.json](real_project.proposed.json)

</details>

[返回项目首页](../README_ZH.md)
