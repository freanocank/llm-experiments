# 2026-09-22_sft_rank16_01

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Completed one-epoch SFT parameter trial: rank16 / lr1e-5. All 1,006 updates, 39,688 supervised tokens and 200 validation translations are saved. Separate COMET/BLEU/chrF scoring is complete. The predeclared comparison endpoint is step 1006. All 248 adapter tensors changed; fresh reload matches loss and greedy tokens, and the base weight hash is unchanged.

inputs/ freezes configuration, data order and runtime; outputs/ contains raw losses, translations and the result at training completion; logs/ records each update. The raw pending-scoring field retains its original timestamp context; later scores live in the separate report. Both jobs shared one GPU, so timings are not serial benchmarks. Final test remains unrun.

[Scoring and comparison report](../../reports/sft-ablation-2026-09-22/README.md)
