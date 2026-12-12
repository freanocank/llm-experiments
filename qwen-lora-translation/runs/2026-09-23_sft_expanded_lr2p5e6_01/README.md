# Halving the learning rate on 6,463 pairs

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We reduced the learning rate from 5 × 10⁻⁶ to 2.5 × 10⁻⁶. We saved a checkpoint every 1,000 steps and again at the end of the run. The selected checkpoint, step 6,463, translated all 200 validation items. The expansion to 6,928 training pairs came later.

- [Run manifest and file hashes](run-manifest.json)
- [Inputs and settings](inputs/)
- [Saved outputs](outputs/)
- [Results and checks](outputs/result.json)
- [Run logs](logs/)
- [Validation results and comparisons](../../reports/sft-expanded-expanded_lr2p5e6-20260923/README.md)

[All runs](../README.md)
