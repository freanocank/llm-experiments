# Revisiting group 47 with TF32 disabled

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We used the original supervised checkpoint and the four candidate translations from group 47 of run C. For each token, we compared the log probability from generation with the one computed during training. With TF32 disabled, the largest absolute difference was 0.000130, below the tolerance of 0.05.

- [Run manifest and file hashes](run-manifest.json)
- [Inputs and settings](inputs/)
- [Saved outputs](outputs/)
- [Results and checks](outputs/result.json)
- [Run logs](logs/)
- [Same inputs with TF32 enabled](../2026-09-22_grpo_precision_audit_03/README.md)

[All runs](../README.md)
