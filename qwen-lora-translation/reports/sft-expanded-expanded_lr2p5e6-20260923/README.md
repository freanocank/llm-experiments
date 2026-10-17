# Expanded SFT: completed half-learning-rate arm

English | [中文](README_ZH.md)

This arm trained from the same 4-bit base on the same 6,463 real project pairs, order, rank 8, last 16 blocks, direct scale 20, batch 1, seed 42 and 6,463 updates. Relative to expanded fresh, only the learning rate changed from 5e-6 to 2.5e-6. The predeclared minimum reference-token-weighted validation loss selects step 6463 (1.28886214). Adapter reload, greedy output and base-weight integrity checks passed. Loss is not translation quality.

| System | COMET ↑ | BLEU ↑ | chrF ↑ |
|---|---:|---:|---:|
| Original B SFT | 0.82941377 | 41.66612 | 52.41027 |
| Expanded fresh (lr5e-6) | 0.83642388 | 43.67481 | 53.87464 |
| Expanded half-rate (lr2.5e-6) | **0.83506309** | **43.56617** | **53.81552** |
| DeepSeek Flash | 0.84656762 | 46.34729 | 55.41035 |

The half-rate arm is lower than fresh by 0.00136 COMET and 0.10863 BLEU in mean scores; the [direct paired comparison](../sft-expanded-lr2p5e6-vs-fresh-20260923/README.md) gives descriptive 95% intervals of −0.00481 to +0.00158 and −0.82855 to +0.65245, both crossing zero. Against DeepSeek, it is lower by 0.01150453 COMET (descriptive 95% interval −0.01719677 to −0.00522909 over 21 group-bootstrap units) and 2.78112 BLEU (−3.90663 to −0.86772). Relative to original B, COMET is higher by 0.00564932 and BLEU by 1.90006. The repeatedly viewed development set, one seed and unadjusted intervals do not establish final independent quality.

All 6,463 updates and 179,858 supervised target tokens completed. All 200 outputs are nonempty and uncapped; 12 analysis-file hashes, the run manifest, IDs and finite per-row COMET scores were verified. Local JSON files retain translations and scores. Final test/challenge remain untouched; references and automatic QE are not human-certified.
