# Trial C with COMET on 10 source texts

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We started from the supervised checkpoint and set the weight on diversity to zero. The model generated four translations per source, giving 40 candidates for COMET to score. In one of the 10 groups, all four candidates received the same reward. The other 9 groups each contributed one update.

- [Run manifest and file hashes](run-manifest.json)
- [Inputs and settings](inputs/)
- [Saved outputs](outputs/)
- [Results and checks](outputs/result.json)
- [Run logs](logs/)
- [Saved checkpoints](../../adapters/2026-09-22_grpo_smoke_02/README.md)

[All runs](../README.md)
