# 2026-09-22_sft_epochs_01

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

All four epochs and 200 matched validation translations per epoch are complete. Epoch-1 replay exactly matches the original B's 248 adapter tensors and file SHA256. The frozen lowest epoch-end validation loss selects epoch 1. Fresh reload has zero loss difference and identical greedy tokens; the base hash is unchanged. See run-manifest.json for input/output/log fingerprints.

- inputs/: frozen configuration, order, code and environment.
- outputs/: epoch metrics, translations, validation losses and technical checks.
- logs/: 4,024 updates, events and scoring logs.

[Results](../../reports/sft-epochs-2026-09-22/README.md)
