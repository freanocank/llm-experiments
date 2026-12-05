[English](README.md) | 中文

<!-- directory-readme: v1 -->

# 运行记录

- [2026-11-17 术语微调数据配比预查](2026-11-17_terminology_mix_audit_01/README_ZH.md) — 语料预查已完成，模型对照待开展。

- [sft_smoke_01](2026-09-22_sft_smoke_01/README_ZH.md)：技术验证通过，末尾归档失败，保留原始记录。
- [sft_smoke_02](2026-09-22_sft_smoke_02/README_ZH.md)：修正归档路径后全流程通过。
- [sft_01](2026-09-22_sft_01/README_ZH.md)：已完成1,006次真实语料更新。
- [valid_ab_01](2026-09-22_valid_ab_01/README_ZH.md)：原版／SFT完整验证集翻译，实时状态见清单。

- [2026-09-22_valid_deepseek_01](2026-09-22_valid_deepseek_01/README_ZH.md): 官方DeepSeek Flash同prompt完成200条，均无异常／截断；密钥未存入本目录。
- [2026-09-22_comet_smoke_01](2026-09-22_comet_smoke_01/README_ZH.md): 失败：导入缺pkg_resources，尚未加载模型；保留控制台并人工核对状态。
- [2026-09-22_comet_smoke_02](2026-09-22_comet_smoke_02/README_ZH.md): 失败：构造器收到class_identifier分派字段，已在后续批次修正。
- [2026-09-22_comet_smoke_03](2026-09-22_comet_smoke_03/README_ZH.md): 失败：COMET公开predict在macOS使用零worker与fork冲突，后续改用1 worker。
- [2026-09-22_comet_smoke_04](2026-09-22_comet_smoke_04/README_ZH.md): 通过：423项权重严格载入，旧position_ids与重建值一致；CPU公开接口相同，MPS差≤2.38e-7。
- [2026-09-22_valid_comet_01](2026-09-22_valid_comet_01/README_ZH.md): 完成A／B／E共600份译文COMET评分；无截断，所有分数有限。

[上一级](../README_ZH.md)

- [2026-09-22_grpo_smoke_01/](2026-09-22_grpo_smoke_01/README_ZH.md) — 概率一致性门槛失败，零更新。
- [2026-09-22_grpo_prob_audit_01/](2026-09-22_grpo_prob_audit_01/README_ZH.md) — 采样与训练路径诊断，零更新。
- [2026-09-22_sft_epochs_01/](2026-09-22_sft_epochs_01/README_ZH.md) — 1／2／3／4轮纯SFT扩展。

- [2026-09-22_sft_rank16_01/](2026-09-22_sft_rank16_01/README_ZH.md) — SFT参数对照，状态见批次清单。
- [2026-09-22_sft_lr5e6_01/](2026-09-22_sft_lr5e6_01/README_ZH.md) — SFT参数对照，状态见批次清单。

- [2026-09-22_grpo_c_01/](2026-09-22_grpo_c_01/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_c_02/](2026-09-22_grpo_c_02/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_d_01/](2026-09-22_grpo_d_01/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_d_02/](2026-09-22_grpo_d_02/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_native_eval_audit_01/](2026-09-22_grpo_native_eval_audit_01/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_precision_audit_01/](2026-09-22_grpo_precision_audit_01/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_precision_audit_02/](2026-09-22_grpo_precision_audit_02/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_precision_audit_03/](2026-09-22_grpo_precision_audit_03/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_smoke_02/](2026-09-22_grpo_smoke_02/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_smoke_c_03/](2026-09-22_grpo_smoke_c_03/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_smoke_d_01/](2026-09-22_grpo_smoke_d_01/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_smoke_d_02/](2026-09-22_grpo_smoke_d_02/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_smoke_f_01/](2026-09-22_grpo_smoke_f_01/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_smoke_f_02/](2026-09-22_grpo_smoke_f_02/README_ZH.md) — GRPO尝试，状态以运行清单为准。

- [2026-09-22_grpo_overflow_audit_01/](2026-09-22_grpo_overflow_audit_01/README_ZH.md)
- [2026-09-22_grpo_smoke_c_04/](2026-09-22_grpo_smoke_c_04/README_ZH.md)
- [2026-09-22_grpo_smoke_d_03/](2026-09-22_grpo_smoke_d_03/README_ZH.md)

- [2026-09-22_sft_rank16_lr5e6_01/](2026-09-22_sft_rank16_lr5e6_01/README_ZH.md)

- [2026-09-22_metricx_smoke_c_01](2026-09-22_metricx_smoke_c_01/README_ZH.md)

- [2026-09-22_metricx_grpo_c_01](2026-09-22_metricx_grpo_c_01/README_ZH.md)

- [2026-09-23_sft_expanded_fresh_01](2026-09-23_sft_expanded_fresh_01/README_ZH.md)
