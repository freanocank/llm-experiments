# Expanded real-data SFT: fresh initialization

English | [中文](README_ZH.md)

Completed 6,463 updates and all 200 validation translations and scores. The predeclared minimum reference-token-weighted validation-loss rule selected step 6,463 (loss 1.27362132) among seven checkpoints. Fresh adapter reload reproduced loss and greedy tokens exactly; base weights are unchanged.

| System | COMET | BLEU | chrF |
|---|---:|---:|---:|
| Base | 0.81678029 | 37.00482 | 47.93549 |
| Original B, 1,006 rows, lr1e-5 | 0.82941377 | 41.66612 | 52.41027 |
| Expanded fresh, 6,463 rows, lr5e-6 | **0.83642388** | **43.67481** | **53.87464** |
| DeepSeek Flash | 0.84656762 | 46.34729 | 55.41035 |

The expanded fresh means exceed previous completed local arms but remain below DeepSeek. Relative COMET is −0.01014 (95% −0.01730 to −0.00250), BLEU −2.67248 (−3.76875 to −0.87301). See the [matched lr5e-6 supplement](../sft-expanded-matched-control-fresh-20260923/README.md); original B is not the continued arm's initializer.

All outputs are retained: no empty or capped generation. Nine format-risk flags are heuristic, not confirmed human errors. COMET scored all 200 full records, with no truncation or length filtering. The nested `COMET_BLEU=PENDING_SEPARATE_SCORING` field is copied historical training output; this directory's aggregate and per-record scores establish the subsequent completed scoring without rewriting original evidence.

Data size and optimization budget both increased (179,858 supervised tokens). This is a single-seed exploratory validation result, not an independent test. Bootstrap uses 21 leakage groups, 2,000 draws, seed42, without multiplicity adjustment. Final test and challenge remain ungenerated.

<!-- directory-readme: v1 -->

| File | Purpose |
|---|---|
| [analysis-manifest.json](analysis-manifest.json) | Completed analysis file hashes |
| [analysis-started.json](analysis-started.json) | Analysis start record |
| [analyze_expanded_sft.py](analyze_expanded_sft.py) | Frozen analysis source copy |
| [analyze_sft_ablation.py](analyze_sft_ablation.py) | Frozen analysis source copy |
| [comet_worker.log](comet_worker.log) | COMET scoring log |
| `comparison.local.json` (local only) | 200 source/reference rows, translations and scores |
| `expanded_fresh_scores.local.json` (local only) | All 200 COMET scores |
| [grpo_client.py](grpo_client.py) | Frozen analysis source copy |
| [grpo_reward_worker.py](grpo_reward_worker.py) | Frozen analysis source copy |
| [grpo_rewards.py](grpo_rewards.py) | Frozen analysis source copy |
| [sft_support.py](sft_support.py) | Frozen analysis source copy |
| [summary.json](summary.json) | Metrics, intervals and historical training results |
| [training_steps.json](training_steps.json) | 6,463 training-step records |
