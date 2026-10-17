# Expanded SFT half-rate arm: step-5000 snapshot

English | [中文](README_ZH.md)

The partial snapshot covers 5,044 of 6,463 updates. Its full 200-row, 7,236-target-token validation loss at step 5000 is **1.30688255**, compared with **1.28919514** for the same-data fresh arm. The half-rate arm's own loss keeps falling, but this does not establish its translation quality. Steps 6000/6463 and full-200 generation/scoring are still pending.

The [chart](training-progress.png) covers training/validation loss, gradients, time, Metal memory and supervised tokens. It was visually inspected, and all 13 snapshot-file hashes match [manifest.json](manifest.json). Final test/challenge remain untouched.
