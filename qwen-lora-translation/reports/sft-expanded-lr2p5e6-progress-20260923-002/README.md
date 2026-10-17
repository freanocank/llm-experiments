# Expanded SFT half-rate arm: step-3000 snapshot

English | [中文](README_ZH.md)

This immutable snapshot covers 3,057 of 6,463 training updates. The full 200-row, 7,236-target-token validation loss at step 3000 is **1.32829809**, compared with **1.31575719** for the same-data fresh arm at that step. The lower-rate arm's own loss decreased from 1.36416666 at step 1000 and 1.34005973 at step 2000. This does not predict its selected endpoint or translation quality.

The [chart](training-progress.png) shows training and validation loss, gradients, update time, Metal allocation and supervised tokens. It was visually inspected, and all 11 snapshot file hashes match [manifest.json](manifest.json). This arm has no complete 200-row translations or COMET/BLEU scores yet. Final test/challenge remain untouched.
