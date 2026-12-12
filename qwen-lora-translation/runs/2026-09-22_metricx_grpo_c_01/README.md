# Why 1,003 groups led to 965 updates

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The model generated four translations per source, or 4,012 candidates in all. In 38 groups, all four candidates received identical rewards. With no preferred translation in those groups, the optimizer skipped them. The checkpoint saved after group 500 had the lowest mean validation MetricX score.

- [Run manifest and file hashes](run-manifest.json)
- [Inputs and settings](inputs/)
- [Saved outputs](outputs/)
- [Results and checks](outputs/result.json)
- [Run logs](logs/)
- [Saved checkpoints](../../adapters/2026-09-22_metricx_grpo_c_01/README.md)

[All runs](../README.md)
