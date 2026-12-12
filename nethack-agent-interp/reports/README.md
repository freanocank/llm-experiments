# Six articles and follow-up evidence

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**[Studies 10–12 · Evidence overview](2026-12-12_studies_10_12.md)**　[Fixed shifts](../runs/2026-12-12_nle_causal_10/README.md) · [Two-step arrival](../runs/2026-12-12_nle_arrival_11/README.md) · [Paired readout](../runs/2026-12-12_nle_readout_12/README.md) · [Coordinate bindings](../runs/2026-12-12_nle_readout_12/outputs/coord_check.md)　48 new starts and 384 two-step trials. Paired readout improved first moves offline. The fixed residual shift did not restore arrival.

**[Study 09 · Goal-sensitive scores and incorrect actions](../runs/2026-12-12_nle_confirm_09/README.md)**　[New starts](../runs/2026-12-12_nle_confirm_09/outputs/results.md) · [Within-room label reversal](../runs/2026-12-12_nle_confirm_09/outputs/swap.md)　In 24 new rooms the 4B model switched on 47/48 equivalent legend edits and 5/48 target changes. Both planned tests passed. In the additional label reversal, only 2/96 actions were correct.

**[Study 08 · Changing the target or a direction word](../runs/2026-12-12_nle_decisions_08/README.md)**　[Evidence tables](../runs/2026-12-12_nle_decisions_08/outputs/observations.md) · [Primary tests](../runs/2026-12-12_nle_decisions_08/outputs/primary.md) · [Matched inputs](../runs/2026-12-12_nle_decisions_08/outputs/matched.md)　Across 96 new starts, neither planned loss test met its threshold. In the exploratory A/B task the 4B model switched for 5/48 target edits and 46/48 irrelevant direction edits.

**[Study 07 · When does a coordinate convention change the first move?](../runs/2026-12-12_nle_context_07/README.md)**　[Paper](../runs/2026-12-12_nle_context_07/outputs/paper.pdf) · [Decision viewer](../runs/2026-12-12_nle_context_07/outputs/review.html) · [Related work](../runs/2026-12-12_nle_context_07/outputs/related.md)　48 new starts. Neither intermediate field count exceeded both endpoints. Equivalent wording shifted 35/36 vertical-goal choices. With reversed clause order, a single-word edit changed 6/30 choices in follow-up, all losing feasibility, four involving ties.

**[Study 06 · Same junction, different time budget](../runs/2026-12-12_nle_budget_06/README.md)**　[Revised paper](../runs/2026-12-12_nle_budget_06/outputs/paper.pdf) · [Interactive decisions](../runs/2026-12-12_nle_budget_06/outputs/review.html) · [Study 05 reanalysis](../runs/2026-12-12_nle_budget_06/outputs/paired05.md)　A digit change never switched the 4B model between returning and exploring in 96 starts. An irrelevant axis convention shifted 16/16 vertical-goal choices west in each of two subsets. Includes a 7B replication and fixed-policy continuations.

**[Study 05 · Can an agent recover from a revisit?](../runs/2026-12-12_nle_recovery_05/README.md)**　[Working paper](../runs/2026-12-12_nle_recovery_05/outputs/paper.pdf) · [32 paired starts](../runs/2026-12-12_nle_recovery_05/outputs/cases.md) · [Protocol](../runs/2026-12-12_nle_recovery_05/inputs/plan.md)　Directional cues led to 26/26 available new cells. Arrivals rose from 4/32 to 5/32 with one cue and 6/32 with repeated cues. Layer-24 swaps rescued 10 choices without additional arrivals.

**[Study 04 · Can an Agent detour on a new map?](../runs/2026-12-12_nle_transfer_04/README.md)**　[15 questions](../runs/2026-12-12_nle_transfer_04/outputs/guide.md) · [Working paper](../runs/2026-12-12_nle_transfer_04/outputs/paper.pdf) · [Cases and trajectories](../runs/2026-12-12_nle_transfer_04/outputs/review.html)　The controller reproduced 91/128 on earlier detours and scored 64/128 on new centered maps, 54/128 after translation. Includes order, loop, search, natural-room and reward controls.

**[Study 03 · Same target, different first step](../runs/2026-12-12_nle_detour_03/README.md)**　[Working paper](../runs/2026-12-12_nle_detour_03/outputs/paper.pdf) · [Paired maps and trajectories](../runs/2026-12-12_nle_detour_03/outputs/review.html)　Supervised steering improved 4B detour choices from 44 to 91 of 128, failed all straight controls, and yielded no descents on eight two-floor tasks. Three models, causal controls and matched states.

**[Study 02 · Why choose south when the target is north?](../runs/2026-12-12_nle_factorial_02/README.md)**　[Case viewer](../runs/2026-12-12_nle_factorial_02/outputs/review.html) · [Working paper](../runs/2026-12-12_nle_factorial_02/outputs/paper.pdf)　48 starts, four goals per start. Logit centering improved two-key arrivals from 78/192 to 116/192. A separate dual-marker check contrasts decodability and action selection.

**[Seeded NLE study](../runs/2026-12-12_nle_causal_01/README.md)** · [Working paper](../runs/2026-12-12_nle_causal_01/outputs/paper.pdf)　A residual swap corrected 17 of 64 first actions. The only additional five-key arrival depended on a tie. A separate target-relocation study used 64 new starts.

## Six exploratory articles

| Article | Evidence | Scope |
|---|---|---|
| 01 | [Mirror screen](../runs/2026-12-12_qwen35_4b_mirror_01/README.md) | 5/8 correct and 1/4 complete pairs. Handoffs withheld. |
| 02 | [Direction cues](../runs/2026-12-12_qwen35_4b_cues_01/README.md) | 8/8 with correct labels. Label-only prompts also worked. |
| 03 | [Map and cue conflict](../runs/2026-12-12_qwen35_4b_cues_01/README.md) | Followed the wrong label 48/48 times on eight maps. Shares one batch of 80 decisions with Article 2. |
| 04 | [Path replay](../data/derived/replay-1031.json) · [Agent choices](../runs/2026-12-12_agent_trap/answers.jsonl) | Removing the cached trap changed the route for one destination. |
| 05 | [Patching at a newline](../runs/2026-12-12_qwen35_4b_patch_01/README.md) | Layer 24 shifted all 8 paired margins. Three first choices changed, one to the reflected target. Two changes involved baseline ties. |
| 06 | [Tool feedback](../runs/2026-12-12_qwen35_4b_feedback_01/README.md) | 8/16 correct first moves. Six wall notices changed all six choices without correcting one. |

Articles 1–3 and 6 use local 4B dsh agents on synthetic maps. Article 4 uses a separate Codex session and offline choices. Article 5 replays the first batch up to a fixed prefix. These tests cannot be pooled to estimate game outcomes.

## Historical records

**December snapshot.** The [trace](../data/raw/trace-1031.jsonl) ends at game time 1031 on level 4, with HP 44/46. The game was incomplete. The 307 skill requests are not a count of model calls. The action log uses a separate skill step counter.

**Blocked exploration.** In the [event table](../data/derived/collisions.csv), search followed 7 of 9 collisions with one listed direction, versus 1 of 16 with several. These 25 events span 24 positions in one game. The list can include obstacles. This association motivates the [search study](../protocols/search.md) and cannot establish why the agent searched.

**September handoff.** The [early handoff sequence](../data/derived/handoff-batches.jsonl) spans game time 3013 to 3100. It contains 29 submission batches, 36 commands and 58 action-log lines. Route hints and inherited state confound comparisons between agents.

**Earlier pilots.** With explicit trap labels, the [0.5B scores](../runs/2026-12-12_qwen25_0p5b_trap/scores.json) favor the correct location in 16/16 cases. For avoidance, A wins all 16 comparisons, giving 8/16 correct and 0/8 fully correct mirror pairs. These are variants of one scenario. The 1.5B attempt failed. Neither model ranking nor causal mechanisms follow from this archive.
