# Trial C with MetricX on 50 source texts

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We started from the supervised checkpoint and set the weight on diversity to zero. The model generated four translations per source, giving 200 candidates for MetricX to score. Rewards varied within every group, so all 50 groups contributed an update.

- [Run manifest and file hashes](run-manifest.json)
- [Inputs and settings](inputs/)
- [Saved outputs](outputs/)
- [Results and checks](outputs/result.json)
- [Run logs](logs/)
- [Saved checkpoints](../../adapters/2026-09-22_metricx_smoke_c_01/README.md)

[All runs](../README.md)
