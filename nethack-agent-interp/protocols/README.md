# Research questions in order

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**[Studies 10–12 · Evidence overview](../reports/2026-12-12_studies_10_12.md)**　[Fixed shifts](../runs/2026-12-12_nle_causal_10/README.md) · [Two-step arrival](../runs/2026-12-12_nle_arrival_11/README.md) · [Paired readout](../runs/2026-12-12_nle_readout_12/README.md) · [Coordinate bindings](../runs/2026-12-12_nle_readout_12/outputs/coord_check.md)　48 new starts and 384 two-step trials. Paired readout improved first moves offline. The fixed residual shift did not restore arrival.

**[Study 09 · Goal-sensitive scores and incorrect actions](../runs/2026-12-12_nle_confirm_09/README.md)**　[New starts](../runs/2026-12-12_nle_confirm_09/outputs/results.md) · [Within-room label reversal](../runs/2026-12-12_nle_confirm_09/outputs/swap.md)　In 24 new rooms the 4B model switched on 47/48 equivalent legend edits and 5/48 target changes. Both planned tests passed. In the additional label reversal, only 2/96 actions were correct.

**[Study 08 · Changing the target or a direction word](../runs/2026-12-12_nle_decisions_08/README.md)**　[Evidence tables](../runs/2026-12-12_nle_decisions_08/outputs/observations.md) · [Primary tests](../runs/2026-12-12_nle_decisions_08/outputs/primary.md) · [Matched inputs](../runs/2026-12-12_nle_decisions_08/outputs/matched.md)　Across 96 new starts, neither planned loss test met its threshold. In the exploratory A/B task the 4B model switched for 5/48 target edits and 46/48 irrelevant direction edits.

**[Study 07 · When does a coordinate convention change the first move?](../runs/2026-12-12_nle_context_07/README.md)**　[Paper](../runs/2026-12-12_nle_context_07/outputs/paper.pdf) · [Decision viewer](../runs/2026-12-12_nle_context_07/outputs/review.html) · [Related work](../runs/2026-12-12_nle_context_07/outputs/related.md)　48 new starts. Neither intermediate field count exceeded both endpoints. Equivalent wording shifted 35/36 vertical-goal choices. With reversed clause order, a single-word edit changed 6/30 choices in follow-up, all losing feasibility, four involving ties.

**[Study 06 · Same junction, different time budget](../runs/2026-12-12_nle_budget_06/README.md)**　[Revised paper](../runs/2026-12-12_nle_budget_06/outputs/paper.pdf) · [Interactive decisions](../runs/2026-12-12_nle_budget_06/outputs/review.html) · [Study 05 reanalysis](../runs/2026-12-12_nle_budget_06/outputs/paired05.md)　A digit change never switched the 4B model between returning and exploring in 96 starts. An irrelevant axis convention shifted 16/16 vertical-goal choices west in each of two subsets. Includes a 7B replication and fixed-policy continuations.

**[Study 05 · Can an agent recover from a revisit?](../runs/2026-12-12_nle_recovery_05/README.md)**　[Working paper](../runs/2026-12-12_nle_recovery_05/outputs/paper.pdf) · [32 paired starts](../runs/2026-12-12_nle_recovery_05/outputs/cases.md) · [Protocol](../runs/2026-12-12_nle_recovery_05/inputs/plan.md)　Directional cues led to 26/26 available new cells. Arrivals rose from 4/32 to 5/32 with one cue and 6/32 with repeated cues. Layer-24 swaps rescued 10 choices without additional arrivals.

**[Study 04 · Can an Agent detour on a new map?](../runs/2026-12-12_nle_transfer_04/README.md)**　[15 questions](../runs/2026-12-12_nle_transfer_04/outputs/guide.md) · [Working paper](../runs/2026-12-12_nle_transfer_04/outputs/paper.pdf) · [Cases and trajectories](../runs/2026-12-12_nle_transfer_04/outputs/review.html)　The controller reproduced 91/128 on earlier detours and scored 64/128 on new centered maps, 54/128 after translation. Includes order, loop, search, natural-room and reward controls.

**[First pilot](../runs/2026-12-12_qwen35_4b_mirror_01/README.md)**　8 valid calls, 5 correct choices, 1/4 complete pairs. The handoff tests were skipped.

These questions are a research backlog. The [six articles](../reports/README.md) cover selected single-step and tool-assisted decisions. The [search design](search.md) remains a proposal.

| Stage | Questions |
|---|---|
| Perception | 01 Can the agent read an ASCII map? 02 Does its action follow a mirrored exit? 03 Does the model encode a spatial map? |
| Action | 04 What triggers search after a collision? 05 Which layers causally affect this choice? 06 Can correct recognition coexist with a wrong move? |
| Memory | 07 Does it retain trap locations? 08 Can it detect a loop? 09 Does feedback from a death change a later attempt? |
| Agent context | 10 Does skill advice drive the choice? 11 Which cue wins when a tool contradicts the map? 12 How do model size and harness interact? 13 What changes at a player handoff? |
| Transfer | 14 Can an intervention shift caution versus exploration? 15 Does the effect generalize to longer games on unseen maps? |
