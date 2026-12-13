# Twelve NetHack studies

[English](README.md) | [中文](README_ZH.md) · [NetHack](../README.md) / `runs/`

<!-- directory-readme: v1 -->

**For the effect of wording, start with [study 9](2026-12-12_nle_confirm_09/README.md).** Rephrasing the same rule changed 47 of 48 first moves. To see where the agent ended up, follow it into [study 11](2026-12-12_nle_arrival_11/README.md).

Studies 1–4 cover routes and detours, 5–8 cover loops and prompts, and 9–12 connect scores to choices and arrivals. The earlier pilots at the end have separate numbers.

## 01–04 · Targets and routes

| Question | Observation | Evidence |
|---|---|---|
| [01 · Do better first moves translate into arrivals?](2026-12-12_nle_causal_01/README.md) | The agent made 17 more correct first moves. It reached one extra target under one rule for breaking ties. | [Draft](2026-12-12_nle_causal_01/outputs/paper.pdf) |
| [02 · What if the goal can be in any direction?](2026-12-12_nle_factorial_02/README.md) | An external correction raised two-step arrivals from 78 to 116 across 192 trials, four targets per starting point. | [Draft](2026-12-12_nle_factorial_02/outputs/paper.pdf) · [Cases](2026-12-12_nle_factorial_02/outputs/review.html) |
| [03 · Will the agent take a detour?](2026-12-12_nle_detour_03/README.md) | Changing the model’s internal activations raised correct first moves on detours from 44/128 to 91/128. On straight routes they fell from 16/64 to 0/64. | [Draft](2026-12-12_nle_detour_03/outputs/paper.pdf) · [Cases](2026-12-12_nle_detour_03/outputs/review.html) |
| [04 · Does moving the map matter?](2026-12-12_nle_transfer_04/README.md) | The same controller picked the right first step on 91/128 old detours, 64/128 new ones and 54/128 after we shifted the new maps on the screen. | [Draft](2026-12-12_nle_transfer_04/outputs/paper.pdf) · [Cases](2026-12-12_nle_transfer_04/outputs/review.html) |

## 05–08 · Retracing steps, exploring and reading instructions

| Question | Observation | Evidence |
|---|---|---|
| [05 · Can it recover from a loop?](2026-12-12_nle_recovery_05/README.md) | A hint sent the agent to an unvisited tile all 26 times it could take one. Across 32 trials, it reached the goal within eight moves five times, up from four. | [Draft](2026-12-12_nle_recovery_05/outputs/paper.pdf) · [Moves](2026-12-12_nle_recovery_05/outputs/cases.md) |
| [06 · Does it matter how many moves are left?](2026-12-12_nle_budget_06/README.md) | Across 96 comparisons, changing the number of moves left never made the 4B model switch between exploring and retracing its steps. | [Draft](2026-12-12_nle_budget_06/outputs/paper.pdf) · [Cases](2026-12-12_nle_budget_06/outputs/review.html) |
| [07 · How much does the wording of a coordinate rule matter?](2026-12-12_nle_context_07/README.md) | For goals due north or south, two ways of stating the same rule led to different moves in 35 of 36 cases. | [Draft](2026-12-12_nle_context_07/outputs/paper.pdf) · [Cases](2026-12-12_nle_context_07/outputs/review.html) |
| [08 · Does changing the target matter more than rewording the rule?](2026-12-12_nle_decisions_08/README.md) | Neither planned test showed a clear loss of viable routes. In a separate task, the 4B model switched moves 46/48 times after a wording change and 5/48 after a target change. | [Tests](2026-12-12_nle_decisions_08/outputs/observations.md) |

## 09–12 · Scores, choices and arrival

| Question | Observation | Evidence |
|---|---|---|
| [09 · Does the pattern hold in 24 new rooms?](2026-12-12_nle_confirm_09/README.md) | Rephrasing the rule changed 47/48 moves. Changing the target changed 5/48. We also swapped the letters on the map. | [Results](2026-12-12_nle_confirm_09/outputs/results.md) · [Swaps](2026-12-12_nle_confirm_09/outputs/swap.md) |
| [10 · What if we change the activations at layer 24?](2026-12-12_nle_causal_10/README.md) | Correct first moves rose from 3 to 31 out of 192. Moves in the opposite direction also rose, from 0 to 17. | [Results](2026-12-12_nle_causal_10/outputs/results.md) · [Free generation](2026-12-12_nle_causal_10/outputs/free.md) |
| [11 · Can the agent finish in two steps?](2026-12-12_nle_arrival_11/README.md) | In the same rooms as study 10, the agent reached 0/48 targets with the fixed vector and 0/48 with its entries shuffled. | [Arrivals](2026-12-12_nle_arrival_11/outputs/outcomes.md) |
| [12 · What if the targets are on adjacent sides?](2026-12-12_nle_readout_12/README.md) | Comparing scores across two requests identified 194/384 correct directions offline. The agent chose 106/384 on its own. Another 144 trials tested coordinate tables in the game. | [Offline](2026-12-12_nle_readout_12/outputs/readout.md) · [Tables](2026-12-12_nle_readout_12/outputs/coord_check.md) |

## Earlier pilots and failed checks

[Mirrors](2026-12-12_qwen35_4b_mirror_01/README.md) → [Valid and conflicting cues](2026-12-12_qwen35_4b_cues_01/README.md) → [Trap case](2026-12-12_agent_trap/README.md) → [Activation replacement](2026-12-12_qwen35_4b_patch_01/README.md) → [Wall feedback](2026-12-12_qwen35_4b_feedback_01/README.md)

The [0.5B model](2026-12-12_qwen25_0p5b_trap/README.md) identified the labeled trap on all 16 prompts but always preferred A when asked how to avoid it. The [1.5B run](2026-12-12_qwen25_1p5b_trap/README.md) failed a numerical check, so it has no comparable score.

[Six questions and their evidence](../reports/README.md) · [Project guide](../README.md)
