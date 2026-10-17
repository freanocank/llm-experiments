# Expanded SFT rank-16 training snapshot

English | [中文](README_ZH.md)

This immutable snapshot covers steps 1–1945 of 6463, the full 200-record validation at step 1000, and six training plots. The reference-token-weighted validation loss at step 1000 is **1.33848480**, versus **1.34898795** for expanded fresh rank 8 on the same data. This intermediate loss difference does not establish translation quality; rank 16 has no completed COMET or BLEU evaluation yet.

All nine source-file hashes in `manifest.json` were verified and the plot was inspected. Training continues in its original run. Final test and challenge sets remain unused.
