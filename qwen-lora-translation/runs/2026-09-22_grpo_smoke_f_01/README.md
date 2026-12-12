# Trial F with COMET on 10 source texts

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We trained a new adapter on the original Qwen model, without a diversity reward. The model generated four translations per source, giving 40 candidates for COMET to score. Rewards varied within every group, so all 10 groups contributed an update.

- [Run manifest and file hashes](run-manifest.json)
- [Inputs and settings](inputs/)
- [Saved outputs](outputs/)
- [Results and checks](outputs/result.json)
- [Run logs](logs/)
- [Saved checkpoints](../../adapters/2026-09-22_grpo_smoke_f_01/README.md)

[All runs](../README.md)
