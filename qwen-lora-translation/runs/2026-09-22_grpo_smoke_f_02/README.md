# Trial F with COMET on 50 source texts

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We trained a new adapter on the original Qwen model, without a diversity reward. The model generated four translations per source, giving 200 candidates for COMET to score. All four candidates tied in three of the 50 groups, leaving 47 updates.

- [Run manifest and file hashes](run-manifest.json)
- [Inputs and settings](inputs/)
- [Saved outputs](outputs/)
- [Results and checks](outputs/result.json)
- [Run logs](logs/)
- [Saved checkpoints](../../adapters/2026-09-22_grpo_smoke_f_02/README.md)

[All runs](../README.md)
