English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

# Run records

- [2026-11-17 terminology fine-tuning mixture audit](2026-11-17_terminology_mix_audit_01/README.md) — Corpus screening complete. Model comparison planned.

- [sft_smoke_01](2026-09-22_sft_smoke_01/README.md): technical checks passed; archival finalization failed, preserved.
- [sft_smoke_02](2026-09-22_sft_smoke_02/README.md): corrected archival path; complete technical pass.
- [sft_01](2026-09-22_sft_01/README.md): complete, 1,006 real SFT updates.
- [valid_ab_01](2026-09-22_valid_ab_01/README.md): full validation-set generation for original/SFT; see live manifest.

- [2026-09-22_valid_deepseek_01](2026-09-22_valid_deepseek_01/README.md): Official DeepSeek Flash completed the same 200 prompts without exceptions or caps; credentials are absent from this run.
- [2026-09-22_comet_smoke_01](2026-09-22_comet_smoke_01/README.md): Failed before model loading: pkg_resources import; console retained and status reconciled.
- [2026-09-22_comet_smoke_02](2026-09-22_comet_smoke_02/README.md): Failed: constructor received class_identifier dispatch metadata; corrected in a later run.
- [2026-09-22_comet_smoke_03](2026-09-22_comet_smoke_03/README.md): Failed: the public COMET predict API combined zero workers with fork on macOS; later run uses one worker.
- [2026-09-22_comet_smoke_04](2026-09-22_comet_smoke_04/README.md): Passed: 423 state entries strictly loaded; reconstructed position_ids equal checkpoint; public CPU scores identical, MPS difference ≤2.38e-7.
- [2026-09-22_valid_comet_01](2026-09-22_valid_comet_01/README.md): Completed COMET scoring of all 600 A/B/E outputs, without truncation or nonfinite scores.

[Parent](../README.md)

- [2026-09-22_grpo_smoke_01/](2026-09-22_grpo_smoke_01/README.md) — Probability-parity gate failed before updates.
- [2026-09-22_grpo_prob_audit_01/](2026-09-22_grpo_prob_audit_01/README.md) — Likelihood path diagnosis.
- [2026-09-22_sft_epochs_01/](2026-09-22_sft_epochs_01/README.md) — Pure-SFT epoch extension.

- [2026-09-22_sft_rank16_01/](2026-09-22_sft_rank16_01/README.md) — SFT parameter trial; see run manifest for state.
- [2026-09-22_sft_lr5e6_01/](2026-09-22_sft_lr5e6_01/README.md) — SFT parameter trial; see run manifest for state.

- [2026-09-22_grpo_c_01/](2026-09-22_grpo_c_01/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_c_02/](2026-09-22_grpo_c_02/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_d_01/](2026-09-22_grpo_d_01/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_d_02/](2026-09-22_grpo_d_02/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_native_eval_audit_01/](2026-09-22_grpo_native_eval_audit_01/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_precision_audit_01/](2026-09-22_grpo_precision_audit_01/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_precision_audit_02/](2026-09-22_grpo_precision_audit_02/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_precision_audit_03/](2026-09-22_grpo_precision_audit_03/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_smoke_02/](2026-09-22_grpo_smoke_02/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_smoke_c_03/](2026-09-22_grpo_smoke_c_03/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_smoke_d_01/](2026-09-22_grpo_smoke_d_01/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_smoke_d_02/](2026-09-22_grpo_smoke_d_02/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_smoke_f_01/](2026-09-22_grpo_smoke_f_01/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_smoke_f_02/](2026-09-22_grpo_smoke_f_02/README.md) — GRPO attempt; live status in its manifest.

- [2026-09-22_grpo_overflow_audit_01/](2026-09-22_grpo_overflow_audit_01/README.md)
- [2026-09-22_grpo_smoke_c_04/](2026-09-22_grpo_smoke_c_04/README.md)
- [2026-09-22_grpo_smoke_d_03/](2026-09-22_grpo_smoke_d_03/README.md)

- [2026-09-22_sft_rank16_lr5e6_01/](2026-09-22_sft_rank16_lr5e6_01/README.md)

- [2026-09-22_metricx_smoke_c_01](2026-09-22_metricx_smoke_c_01/README.md)

- [2026-09-22_metricx_grpo_c_01](2026-09-22_metricx_grpo_c_01/README.md)

- [2026-09-23_sft_expanded_fresh_01](2026-09-23_sft_expanded_fresh_01/README.md)

- [2026-09-22_metricx_smoke_d_01](2026-09-22_metricx_smoke_d_01/README.md)

- [2026-09-22_metricx_grpo_d_01](2026-09-22_metricx_grpo_d_01/README.md)

- [2026-09-23_sft_expanded_continue_01](2026-09-23_sft_expanded_continue_01/README.md)
