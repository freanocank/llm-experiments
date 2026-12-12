# Training a fresh adapter on 6,463 pairs

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We initialized a new adapter for the expanded corpus. We saved a checkpoint every 1,000 steps and again at the end of the run. The selected checkpoint, step 6,463, translated all 200 validation items. The expansion to 6,928 training pairs came later.

- [Run manifest and file hashes](run-manifest.json)
- [Inputs and settings](inputs/)
- [Saved outputs](outputs/)
- [Results and checks](outputs/result.json)
- [Run logs](logs/)
- [Saved checkpoints](../../adapters/2026-09-23_sft_expanded_fresh_01/README.md)
- [Validation results and comparisons](../../reports/sft-expanded-expanded_fresh-20260923/README.md)

[All runs](../README.md)
