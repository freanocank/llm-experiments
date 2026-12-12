# Twelve NetHack studies

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Open a study for its protocol and data. The numbers below belong to the engine studies. Earlier pilots have their own numbering.

## 01–04 · Targets and routes

| Question | Observation | Evidence |
|---|---|---|
| [01 · Do better first moves translate into arrivals?](2026-12-12_nle_causal_01/README.md) | 17 first moves were corrected. The one extra arrival depended on how ties were broken. | [Draft](2026-12-12_nle_causal_01/outputs/paper.pdf) |
| [02 · What if the goal can be in any direction?](2026-12-12_nle_factorial_02/README.md) | With four targets per start, external correction raised two-step arrivals from 78/192 to 116/192. | [Draft](2026-12-12_nle_factorial_02/outputs/paper.pdf) · [Cases](2026-12-12_nle_factorial_02/outputs/review.html) |
| [03 · Will the agent take a detour?](2026-12-12_nle_detour_03/README.md) | Detours improved from 44/128 to 91/128. Straight routes fell from 16/64 to 0/64. | [Draft](2026-12-12_nle_detour_03/outputs/paper.pdf) · [Cases](2026-12-12_nle_detour_03/outputs/review.html) |
| [04 · Does moving the map matter?](2026-12-12_nle_transfer_04/README.md) | The same intervention scored 91/128 on old cases, 64/128 on centered new maps and 54/128 after translation. | [Draft](2026-12-12_nle_transfer_04/outputs/paper.pdf) · [Cases](2026-12-12_nle_transfer_04/outputs/review.html) |

## 05–08 · History, budget and prompts

| Question | Observation | Evidence |
|---|---|---|
| [05 · Can it recover from a loop?](2026-12-12_nle_recovery_05/README.md) | A hint led to an unseen tile in all 26 eligible states. Eight-step arrivals rose from 4/32 to 5/32. | [Draft](2026-12-12_nle_recovery_05/outputs/paper.pdf) · [Moves](2026-12-12_nle_recovery_05/outputs/cases.md) |
| [06 · Does the remaining budget matter?](2026-12-12_nle_budget_06/README.md) | The 4B model never switched between backtracking and exploration in 96 budget comparisons. | [Draft](2026-12-12_nle_budget_06/outputs/paper.pdf) · [Cases](2026-12-12_nle_budget_06/outputs/review.html) |
| [07 · Does sentence order matter?](2026-12-12_nle_context_07/README.md) | Equivalent text changed 35/36 decisions on the north–south axis. Lost routes were counted separately. | [Draft](2026-12-12_nle_context_07/outputs/paper.pdf) · [Cases](2026-12-12_nle_context_07/outputs/review.html) |
| [08 · What changes a move?](2026-12-12_nle_decisions_08/README.md) | Both planned tests failed. A separate two-target task motivated Study 09. | [Tests](2026-12-12_nle_decisions_08/outputs/observations.md) |

## 09–12 · Scores, choices and arrival

| Question | Observation | Evidence |
|---|---|---|
| [09 · Does it repeat in fresh rooms?](2026-12-12_nle_confirm_09/README.md) | Equivalent edits changed 47/48 moves and target changes affected 5/48. Swapping labels tested letter bias. | [Results](2026-12-12_nle_confirm_09/outputs/results.md) · [Swaps](2026-12-12_nle_confirm_09/outputs/swap.md) |
| [10 · Can a fixed shift help?](2026-12-12_nle_causal_10/README.md) | The cue lost some of its score advantage. The test for better target choices failed. | [Results](2026-12-12_nle_causal_10/outputs/results.md) · [Free generation](2026-12-12_nle_causal_10/outputs/free.md) |
| [11 · Does the agent arrive?](2026-12-12_nle_arrival_11/README.md) | On Study 10 maps, the layer 24 shift and its permutation each reached 0/48 targets. | [Arrivals](2026-12-12_nle_arrival_11/outputs/outcomes.md) |
| [12 · What transfers to right-angle layouts?](2026-12-12_nle_readout_12/README.md) | Raw choices scored 106/384. Offline subtraction scored 194/384. Another 144 trials ran in the engine. | [Offline](2026-12-12_nle_readout_12/outputs/readout.md) · [Tables](2026-12-12_nle_readout_12/outputs/coord_check.md) |

## Earlier pilots and failed checks

[Mirrors](2026-12-12_qwen35_4b_mirror_01/README.md) → [Valid and conflicting cues](2026-12-12_qwen35_4b_cues_01/README.md) → [Trap case](2026-12-12_agent_trap/README.md) → [Activation replacement](2026-12-12_qwen35_4b_patch_01/README.md) → [Wall feedback](2026-12-12_qwen35_4b_feedback_01/README.md)

The earlier trap test has [0.5B scores](2026-12-12_qwen25_0p5b_trap/README.md) and a [failed 1.5B numerical check](2026-12-12_qwen25_1p5b_trap/README.md). These records cannot support a model ranking.

[Six questions and their evidence](../reports/README.md) · [Project guide](../README.md)
