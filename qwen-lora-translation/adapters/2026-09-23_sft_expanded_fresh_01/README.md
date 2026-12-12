# Training a fresh adapter on the expanded corpus

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We selected the checkpoint at step 6,463. Lower validation loss means the model assigned higher log probabilities, on average, to the reference tokens. The repository includes the configurations. Weights remain local.

| Step | Validation loss |
|---:|---:|
| 1,000 | 1.34899 |
| 2,000 | 1.32069 |
| 3,000 | 1.31576 |
| 4,000 | 1.30031 |
| 5,000 | 1.28920 |
| 6,000 | 1.28095 |
| 6,463 | 1.27362 |

- [Training log and run status](../../runs/2026-09-23_sft_expanded_fresh_01/README.md)
- [Checkpoint selection](selection.json)
- [step-1000](step-1000/)
- [step-2000](step-2000/)
- [step-3000](step-3000/)
- [step-4000](step-4000/)
- [step-5000](step-5000/)
- [step-6000](step-6000/)
- [step-6463](step-6463/)

[All adapters](../README.md)
