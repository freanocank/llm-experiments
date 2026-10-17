# Proposed configurations

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Real-data identities and SFT settings are frozen. The actual SFT configuration is [the run snapshot](../runs/2026-09-22_sft_01/inputs/config.json), used by run_ek2_sft.py; the YAML is an unused historical proposal. GRPO and final evaluation settings remain pending.

- [experiment.json](experiment.json) — Overall design, model identity and paired generation settings
- [mlx_lora.proposed.yaml](mlx_lora.proposed.yaml) — Unresolved MLX LoRA draft; null fields must be resolved
- [evaluation.json](evaluation.json) — Metric definitions, failure accounting and blind-review policy
- [dataset.schema.json](dataset.schema.json) — Minimal generic segment schema; enriched real exports use curated_dataset.schema.json
- [comparison_arms.json](comparison_arms.json) — Canonical six-system × two-input-condition matrix, cell IDs and declared contrasts; execution remains pending
- [grpo.proposed.json](grpo.proposed.json) — EAMT method attribution, independent GRPO branches and fixed paper weights; backend and run settings unresolved
- [real_project.proposed.json](real_project.proposed.json) — Active real-corpus plan for ParaTranz 5600; automatic curation and grouped splits completed; SFT runtime verified

- [curated_dataset.schema.json](curated_dataset.schema.json) — Enriched real-record schema; SFT consumes the separate messages export

[Parent](../README.md)

- [grpo_20260922.json](grpo_20260922.json) — GRPO technical-smoke protocol; first probability-parity gate failed before updates.
- [sft_epochs_20260922.json](sft_epochs_20260922.json) — Frozen pure-SFT 1/2/3/4-epoch extension.

- [sft_ablation_20260922.json](sft_ablation_20260922.json) — Frozen rank and learning-rate comparisons.

- [grpo_20260922_v2.json](grpo_20260922_v2.json) — FP32 tensor protocol; preserved failed formal attempt.

- [grpo_20260922_v3.json](grpo_20260922_v3.json) — Full FP32 matrix arithmetic and historical-precision evaluation in another process.

- [final_evaluation_20260922.json](final_evaluation_20260922.json)
- [final_evaluation_20260922_v2.json](final_evaluation_20260922_v2.json)
- [grpo_20260922_v4.json](grpo_20260922_v4.json)

- [sft_factorial_20260922.json](sft_factorial_20260922.json)

- [grpo_20260922_v5_metricx.json](grpo_20260922_v5_metricx.json)

- [sft_expanded_20260923.json](sft_expanded_20260923.json)

- [sft_expanded_lr2p5e6_20260923.json](sft_expanded_lr2p5e6_20260923.json) — Frozen but not started: expanded-corpus half-learning-rate single-variable arm; start only after the active continuation is assessed.
