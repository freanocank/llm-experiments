# Supervised fine-tuning at rank 16 with a learning rate of 1 × 10⁻⁵

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Doubling the LoRA rank from 8 to 16 doubled the number of trainable parameters. The learning rate stayed at 1 × 10⁻⁵. After one pass over 1,006 pairs, validation loss was 1.34263. We then translated all 200 validation items with this checkpoint.

- [Run manifest and file hashes](run-manifest.json)
- [Inputs and settings](inputs/)
- [Saved outputs](outputs/)
- [Results and checks](outputs/result.json)
- [Run logs](logs/)
- [Saved checkpoints](../../adapters/2026-09-22_sft_rank16_01/README.md)
- [Validation results and comparisons](../../reports/sft-ablation-2026-09-22/README.md)

[All runs](../README.md)
