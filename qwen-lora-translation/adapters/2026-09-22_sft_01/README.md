# Validation loss during the first supervised run

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We selected the checkpoint at step 1,006. Lower validation loss means the model assigned higher log probabilities, on average, to the reference tokens. The repository includes the configurations. Weights remain local.

| Step | Validation loss |
|---:|---:|
| 250 | 1.38106 |
| 500 | 1.37541 |
| 750 | 1.35424 |
| 1,000 | 1.34729 |
| 1,006 | 1.34422 |

- [Training log and run status](../../runs/2026-09-22_sft_01/README.md)
- [Checkpoint selection](selection.json)
- [step-0250](step-0250/)
- [step-0500](step-0500/)
- [step-0750](step-0750/)
- [step-1000](step-1000/)
- [step-1006](step-1006/)

[All adapters](../README.md)
