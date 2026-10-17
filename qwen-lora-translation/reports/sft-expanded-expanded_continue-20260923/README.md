# Expanded real-corpus SFT: continuation from the small-data adapter

English | [中文](README_ZH.md)

Completed 6,463 updates and scored all 200 validation translations. The predeclared minimum-loss rule selected step 6463 (reference-token-weighted loss 1.27379942). Adapter reload matched the loss and greedy probe; base weights stayed unchanged.

| System | COMET | BLEU | chrF |
|---|---:|---:|---:|
| Base | 0.81678 | 37.00482 | 47.93549 |
| Original B (1,006 rows) | 0.82941 | 41.66612 | 52.41027 |
| Expanded continuation (6,463 rows) | **0.83446** | **44.44966** | **54.47295** |
| DeepSeek Flash | 0.84657 | 46.34729 | 55.41035 |

Against DeepSeek, COMET differs by -0.01211 and BLEU by -1.89763. Continuation raises BLEU versus expanded fresh but lowers COMET; see the [matched-control supplement](../sft-expanded-matched-control-both-20260923/README.md) for paired intervals.

All 200 translations were nonempty and within the generation cap; 7 structural-risk flags await human judgment. COMET scored full texts without truncation or dropped items. The training result field `COMET_BLEU=PENDING_SEPARATE_SCORING` is historical; this report contains the subsequent completed scores.

Continuation starts from a development-selected small-data lr5e-6 adapter with a fresh optimizer, then trains on the same 6,463 rows. It therefore includes earlier exposure absent from expanded fresh. Single seed, repeated development-set inspection, unadjusted 21-group paired intervals. Final test/challenge remain unused.

<!-- directory-readme: v1 -->

| File | Purpose |
|---|---|
| [analysis-manifest.json](analysis-manifest.json) | Analysis file hashes |
| [analysis-started.json](analysis-started.json) | Analysis start record |
| [analyze_expanded_sft.py](analyze_expanded_sft.py) | Frozen analysis source copy |
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | Frozen analysis source copy |
| [comet_worker.log](comet_worker.log) | COMET worker log |
| `comparison.local.json` (local only) | Full record texts and scores |
| `expanded_continue_scores.local.json` (local only) | Full record texts and scores |
| [grpo_client.py](grpo_client.py) | Frozen analysis source copy |
| [grpo_reward_worker.py](grpo_reward_worker.py) | Frozen analysis source copy |
| [grpo_rewards.py](grpo_rewards.py) | Frozen analysis source copy |
| [sft_support.py](sft_support.py) | Frozen analysis source copy |
| [summary.json](summary.json) | Metrics, intervals and run result |
| [training_steps.json](training_steps.json) | 6,463 training-step records |
