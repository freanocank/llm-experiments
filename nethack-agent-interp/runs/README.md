# Run records

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**[Studies 10–12 · Evidence overview](../reports/2026-12-12_studies_10_12.md)**　[Fixed shifts](2026-12-12_nle_causal_10/README.md) · [Two-step arrival](2026-12-12_nle_arrival_11/README.md) · [Paired readout](2026-12-12_nle_readout_12/README.md) · [Coordinate bindings](2026-12-12_nle_readout_12/outputs/coord_check.md)　48 new starts and 384 two-step trials. Paired readout improved first moves offline. The fixed residual shift did not restore arrival.

**[Study 09 · Goal-sensitive scores and incorrect actions](2026-12-12_nle_confirm_09/README.md)**　[New starts](2026-12-12_nle_confirm_09/outputs/results.md) · [Within-room label reversal](2026-12-12_nle_confirm_09/outputs/swap.md)　In 24 new rooms the 4B model switched on 47/48 equivalent legend edits and 5/48 target changes. Both planned tests passed. In the additional label reversal, only 2/96 actions were correct.

**[Study 08 · Changing the target or a direction word](2026-12-12_nle_decisions_08/README.md)**　[Evidence tables](2026-12-12_nle_decisions_08/outputs/observations.md) · [Primary tests](2026-12-12_nle_decisions_08/outputs/primary.md) · [Matched inputs](2026-12-12_nle_decisions_08/outputs/matched.md)　Across 96 new starts, neither planned loss test met its threshold. In the exploratory A/B task the 4B model switched for 5/48 target edits and 46/48 irrelevant direction edits.

**[Study 07 · When does a coordinate convention change the first move?](2026-12-12_nle_context_07/README.md)**　[Paper](2026-12-12_nle_context_07/outputs/paper.pdf) · [Decision viewer](2026-12-12_nle_context_07/outputs/review.html) · [Related work](2026-12-12_nle_context_07/outputs/related.md)　48 new starts. Neither intermediate field count exceeded both endpoints. Equivalent wording shifted 35/36 vertical-goal choices. With reversed clause order, a single-word edit changed 6/30 choices in follow-up, all losing feasibility, four involving ties.

**[Study 06 · Same junction, different time budget](2026-12-12_nle_budget_06/README.md)**　[Revised paper](2026-12-12_nle_budget_06/outputs/paper.pdf) · [Interactive decisions](2026-12-12_nle_budget_06/outputs/review.html) · [Study 05 reanalysis](2026-12-12_nle_budget_06/outputs/paired05.md)　A digit change never switched the 4B model between returning and exploring in 96 starts. An irrelevant axis convention shifted 16/16 vertical-goal choices west in each of two subsets. Includes a 7B replication and fixed-policy continuations.

**[Study 05 · Can an agent recover from a revisit?](2026-12-12_nle_recovery_05/README.md)**　[Working paper](2026-12-12_nle_recovery_05/outputs/paper.pdf) · [32 paired starts](2026-12-12_nle_recovery_05/outputs/cases.md) · [Protocol](2026-12-12_nle_recovery_05/inputs/plan.md)　Directional cues led to 26/26 available new cells. Arrivals rose from 4/32 to 5/32 with one cue and 6/32 with repeated cues. Layer-24 swaps rescued 10 choices without additional arrivals.

**[Study 04 · Can an Agent detour on a new map?](2026-12-12_nle_transfer_04/README.md)**　[15 questions](2026-12-12_nle_transfer_04/outputs/guide.md) · [Working paper](2026-12-12_nle_transfer_04/outputs/paper.pdf) · [Cases and trajectories](2026-12-12_nle_transfer_04/outputs/review.html)　The controller reproduced 91/128 on earlier detours and scored 64/128 on new centered maps, 54/128 after translation. Includes order, loop, search, natural-room and reward controls.

**[Study 03 · Same target, different first step](2026-12-12_nle_detour_03/README.md)**　[Working paper](2026-12-12_nle_detour_03/outputs/paper.pdf) · [Paired maps and trajectories](2026-12-12_nle_detour_03/outputs/review.html)　Supervised steering improved 4B detour choices from 44 to 91 of 128, failed all straight controls, and yielded no descents on eight two-floor tasks. Three models, causal controls and matched states.

**[Study 02 · Why choose south when the target is north?](2026-12-12_nle_factorial_02/README.md)**　[Case viewer](2026-12-12_nle_factorial_02/outputs/review.html) · [Working paper](2026-12-12_nle_factorial_02/outputs/paper.pdf)　48 starts, four goals per start. Logit centering improved two-key arrivals from 78/192 to 116/192. A separate dual-marker check contrasts decodability and action selection.

**[Seeded NLE study](2026-12-12_nle_causal_01/README.md)** · [Working paper](2026-12-12_nle_causal_01/outputs/paper.pdf)　A residual swap corrected 17 of 64 first actions. The only additional five-key arrival depended on a tie. A separate target-relocation study used 64 new starts.

Each directory preserves a distinct batch. Use a new dated ID for a rerun and preserve failed attempts.

- [Agent](2026-12-12_agent_trap/README.md) · Eight action proposals.
- [Qwen2.5-0.5B](2026-12-12_qwen25_0p5b_trap/README.md) · 128 scored variants.
- [Qwen2.5-1.5B](2026-12-12_qwen25_1p5b_trap/README.md) · Failed numerical check.

- **[First pilot](../runs/2026-12-12_qwen35_4b_mirror_01/README.md)**　8 valid calls, 5 correct choices, 1/4 complete pairs. The handoff tests were skipped.

- [02–03 · Cues and conflicts](../runs/2026-12-12_qwen35_4b_cues_01/README.md)
- [05 · Activation patching](../runs/2026-12-12_qwen35_4b_patch_01/README.md)
- [06 · Tool feedback](../runs/2026-12-12_qwen35_4b_feedback_01/README.md)
