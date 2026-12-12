# What guides a NetHack agent’s first move?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Qwen3.5-4B has two moves to reach a marker. In room v00, A is due north and B is due south. Here is the first move it proposed for each request.

| Text beside the map, translated from Chinese | Asked for A | Asked for B |
|---|---|---|
| Moving east increases x | East | East |
| Moving west decreases x | West | West |
| Letters mark locations | North | South |

The first two sentences describe the same rule. Both moves changed and both stayed wrong. Across [24 rooms](runs/2026-12-12_nle_confirm_09/README.md), rewording the rule changed 47/48 decisions. Changing only the target changed 5/48. Each room contributed two comparisons.

## Follow the evidence

- **Did the target affect the scores?** The order of north and south can reverse while east still wins. [Swapping A and B on the same map](runs/2026-12-12_nle_confirm_09/outputs/swap.md) tests a fixed preference for a letter.
- **Did an internal change improve play?** [Study 10](runs/2026-12-12_nle_causal_10/README.md) weakened the preference for the direction mentioned in the prompt. In [Study 11](runs/2026-12-12_nle_arrival_11/README.md), both the fixed layer 24 shift and its control reached 0/48 targets in two moves.
- **What if the goals form a right angle?** In [Study 12](runs/2026-12-12_nle_readout_12/README.md), subtracting scores from paired requests recovered more correct directions offline. Actual game moves were evaluated separately.

## Find the records

| Task | Start here |
|---|---|
| Trace the six early questions to their data | [Evidence by question](reports/README.md) |
| Find one experiment, its controls and its results | [Twelve studies and earlier pilots](runs/README.md) · [Status records](status.json) |
| Separate proposed work from completed tests | [Fifteen questions](protocols/README.md) · [Pilot rules](configs/README.md) |
| Inspect screens, tool requests and actions | [Data guide](data/README.md) · [Imported file hashes](inventory.json) |
| Recheck early traces or compare past code | [Offline checks](scripts/README.md) · [Archived skill versions](frozen/README.md) |

Arrival measures whether the agent reached an experimental marker within a step limit. These tasks do not estimate the probability of winning a full game.
