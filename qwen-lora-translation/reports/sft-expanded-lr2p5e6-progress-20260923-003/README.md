# Expanded SFT half-rate arm: step-4000 snapshot

English | [中文](README_ZH.md)

This partial snapshot covers 4,511 of 6,463 updates. The full 200-row, 7,236-target-token validation loss at step 4000 is **1.31307403**, versus **1.30031004** for the same-data fresh arm at the same step. The half-rate arm improved from its own step-3000 loss of 1.32829809, but its final selected checkpoint and translation quality remain unknown.

The [chart](training-progress.png) shows losses, gradients, update time, Metal allocation and supervised tokens. It was visually inspected and 12 snapshot-file hashes match [manifest.json](manifest.json). No full-200 translation or COMET/BLEU score exists for this arm yet; final test/challenge remain untouched.
