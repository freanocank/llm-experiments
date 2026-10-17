# Expanded SFT half-rate arm: step-6000 snapshot

English | [中文](README_ZH.md)

The partial snapshot covers 6,156 of 6,463 updates. Full 200-row, 7,236-target-token validation loss at step 6000 is **1.29542584**, versus **1.28094694** for the original-rate expanded fresh arm. The half-rate arm's own loss keeps falling, but step 6463 and full translation/COMET/BLEU/chrF evaluation remain pending. Loss does not establish translation quality.

The [chart](training-progress.png) was visually inspected, and all 14 snapshot-file hashes match [manifest.json](manifest.json). Final test/challenge remain untouched.
