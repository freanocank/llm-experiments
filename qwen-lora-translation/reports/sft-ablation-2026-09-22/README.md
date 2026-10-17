# SFT parameter comparison

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Both trials completed training, all 200 validation translations per arm and separate scoring under the [fixed protocol](../../docs/10-SFT参数对照.md). Each starts independently from the same base, with the same 1,006 real training records, exact order, 39,688 supervised tokens and step-1006 endpoint. Last 16 layers, direct scale20, batch1, clip1 and seed42 are fixed.

| Configuration | Validation loss | COMET | BLEU | chrF |
|---|---:|---:|---:|---:|
| Original rank8 / lr1e-5 | 1.34422 | 0.82941 | 41.6661 | 52.4103 |
| rank16 / lr1e-5 | 1.34263 | 0.82512 | 41.3010 | 52.2211 |
| rank8 / lr5e-6 | 1.35062 | 0.83157 | 42.2353 | 52.7085 |

| Contrast against original | COMET delta [95% interval] | BLEU delta [95% interval] | chrF delta [95% interval] |
|---|---|---|---|
| rank16 | −0.00430 [−0.00834, −0.00079] | −0.3651 [−1.3230, 0.5210] | −0.1891 [−0.9000, 0.5030] |
| lr5e-6 | +0.00216 [−0.00414, 0.00877] | +0.5692 [−0.1720, 1.4185] | +0.2982 [−0.2470, 0.9385] |

Rank16 reduced COMET under these fixed settings; slightly lower validation loss did not imply better translations. Halving the learning rate improved averages, but all three paired intervals include zero. Both remain below the matched DeepSeek control (COMET 0.84657, BLEU 46.3473, chrF 55.4104). Original B and GRPO initialization are retained.

Intervals use 2,000 paired bootstrap samples of 21 leakage groups with shared draws and seed42, without multiplicity correction. This is one training seed on development validation, not an independent final test. Project references are not certified gold; flagged reference issues remain in the main statistics. COMET changes are not human win rates. The new arms have 11/9 rule-based format-risk records, respectively, with no empty or capped outputs.

The two new training processes overlapped. Update times were 1,034.24/1,042.33 seconds and peak Metal allocations 10.4745/10.3756 GB; the historical serial control was 569.97 seconds/10.3751 GB. These are not matched serial speed or energy benchmarks. GPU utilization averaged 90.42% during the training sample and 90.5% during a later generation sample; minimum available-memory ratios were 34%/53%. Swap growth was zero within each short window, but swap had increased around startup. Counters are device-wide. The third rank16+lr5e-6 arm was not run.

`summary.json` contains metrics, intervals, signatures and limitations; `comparison.local.json` retains matched source/reference/system outputs; the two `*_scores.local.json` files retain segment COMET scores; `bootstrap_deltas.json` retains resamples; `training_steps.json` combines 3,018 update records from three arms. `analysis-manifest.json` hashes the analysis evidence. COMET used the existing strict MPS float32 evaluator; code and dependencies are snapshotted here. `concurrency-profile.local.json` and `generation-profile.local.json` retain resource samples.

The [workbook](../workbook-2026-09-22/README.md) appends 400 translations, the parameter matrix, step logs and six editable charts; reviewer column J is preserved. Final test300/challenge100 remain ungenerated and formal GRPO remains unrun. No new DeepSeek calls, model downloads or runtime installs were needed. Pending-scoring fields in immutable run outputs preserve the state at training completion; later scores live separately in this report.

[Parent](../README.md)
