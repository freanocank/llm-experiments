# Pure-SFT epoch comparison

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Four continuous epochs, all 200 matched validation translations per epoch, scoring and fresh reload checks are complete. The predeclared lowest epoch-end validation loss selects epoch 1. Training loss keeps falling while held-out loss rises; later epochs do not provide additional validation gains in this configuration.

| Epoch | Train loss | Valid loss | COMET | BLEU | chrF |
|---|---:|---:|---:|---:|---:|
| 1 | 1.2987 | 1.3442 | 0.8294 | 41.67 | 52.41 |
| 2 | 0.9834 | 1.4679 | 0.8249 | 41.67 | 52.06 |
| 3 | 0.6850 | 1.5778 | 0.8188 | 40.62 | 51.87 |
| 4 | 0.4460 | 1.7703 | 0.8087 | 38.66 | 50.58 |

Epoch 4 minus epoch 1, paired story-group bootstrap 95% intervals: COMET -0.0207 [-0.0308, -0.0118]；BLEU -3.0109 [-4.7398, -1.0185]；chrF -1.8287 [-3.0528, -0.6378]. There are 200 records in 21 groups, 2,000 resamples and seed 42. All systems share draws. Intervals are descriptive, unadjusted for multiple comparisons and checkpoint selection. Per-record COMET increases are not human win rates.

Epoch 1 was replayed to reconstruct the missing original Adam state. All 248 adapter tensors and the file SHA256 match the original B exactly. The batch contains 4,024 updates, 4882.7 update seconds and 6533.4 training/validation seconds, including replay. Runtime varies with actual execution conditions; no power/energy measurement was taken. Peak MLX Metal memory is approximately 10.376 GB, not whole-machine RAM.

Adapters and optimizer states are retained for all four epochs. Fresh reload of the selected epoch has zero probe-loss difference and identical greedy tokens; base weights are unchanged. Original B and GRPO initializers are preserved. Existing DeepSeek outputs were reused. Final test300 and challenge100 remain ungenerated.

User-flagged validation example 016 has a questionable project reference: the installed script uses the English line as a failure notification with a major score penalty. 'Take on' means bear the opposing spell, while base/epoch1 incorrectly translate it as cast. The reference/version issue is recorded separately, with no post-hoc deletion or replacement of frozen references or outputs. Project translations are not independently certified gold.

The [editable workbook](../workbook-2026-09-22/README.md) contains all six systems' translations on 200 records, reviewer notes in column J, a separate epoch matrix, all 4,024 training steps, native charts and paired intervals.

| File | Purpose |
|---|---|
| summary.json | Metrics, intervals, technical checks and limitations |
| comparison.local.json | All source/reference/translations and scores; local only |
| bootstrap_deltas.json | Paired resampled differences |
| analyze_sft_epochs.py | Frozen analysis code |
| README_ZH.md | Chinese guide |

[Raw run](../../runs/2026-09-22_sft_epochs_01/README.md) · [Protocol](../../docs/09-纯SFT轮数对照.md) · [Parent](../README.md)
