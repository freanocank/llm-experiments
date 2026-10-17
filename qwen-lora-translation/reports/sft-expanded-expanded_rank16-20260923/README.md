# Expanded SFT: rank16 full 200-row validation

Relative to expanded fresh, the only training-value change is LoRA rank 8 to 16. The same quantized base, 6,463 real pairs and order, last 16 layers, scale 20, batch 1, learning rate 5e-6, seed 42, 6,463 updates, and validation rule were used. Step 6,463 had the lowest predeclared token-weighted validation loss (1.26541202); adapter reload and unchanged-base checks passed.

| System | COMET ↑ | BLEU ↑ | chrF ↑ |
|---|---:|---:|---:|
| Expanded fresh rank8 | 0.83642388 | 43.67481 | 53.87464 |
| Expanded rank16 | **0.83561400** | **43.92751** | **54.09434** |
| DeepSeek Flash | 0.84656762 | 46.34729 | 55.41035 |

The [paired comparison](../sft-expanded-rank16-vs-fresh-20260923/README.md) gives rank16 minus rank8 COMET −0.00081 (95% descriptive group-bootstrap interval −0.00452 to +0.00287) and BLEU +0.25271 (−0.47236 to +1.22224); both intervals cross zero. Versus DeepSeek, COMET is −0.01095 and BLEU −2.41978. The validation set has been inspected repeatedly and these intervals are not adjusted for multiple comparisons. Final test/challenge data were not used.

All 14 input and 12 output hashes in the run manifest were checked, as were all 200 complete uncapped translations and finite per-row COMET scores. The report seals 12 analysis files. [Training curves](../sft-expanded-rank16-progress-20260923-final/README.md) are saved separately. Single seed and automatic QE screening limit the conclusion.
