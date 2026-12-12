# Supervised fine-tuning at rank 16 with a learning rate of 5 × 10⁻⁶

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We doubled the LoRA rank from 8 to 16 and halved the learning rate from 1 × 10⁻⁵ to 5 × 10⁻⁶. After one pass over 1,006 pairs, validation loss was 1.34499. We then translated all 200 validation items with this checkpoint.

- [Run manifest and file hashes](run-manifest.json)
- [Inputs and settings](inputs/README.md)
- [Saved outputs](outputs/README.md)
- [Results and checks](outputs/result.json)
- [Run logs](logs/README.md)
- [Saved checkpoints](../../adapters/2026-09-22_sft_rank16_lr5e6_01/README.md)
- [Validation results and comparisons](../../reports/sft-ablation-2026-09-22/README.md)

[All runs](../README.md)
