# What guides a NetHack agent’s first move?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The agent sees a map and has two moves to reach a letter. In room v00, **A is due north and B is due south**. We asked Qwen3.5-4B to go to A, then started over in the same room and asked it to go to B.

| Text beside the map, translated from Chinese | Asked for A | Asked for B |
|---|---|---|
| Moving east increases x | East | East |
| Moving west decreases x | West | West |
| Letters mark locations | North | South |

The first two sentences describe the same rule. Rewording it made the agent switch from one wrong move to another. With a sentence about the labels, the agent picked the right direction for each target.

Across [24 rooms](runs/2026-12-12_nle_confirm_09/README.md), the first move changed in **47 of 48** comparisons when we reworded the rule and **5 of 48** when we changed the target. Each room supplied two comparisons of each kind.

## Did the agent notice which letter we asked for?

The scores for north and south could change places even when east still had the highest score. [Swapping A and B on the map](runs/2026-12-12_nle_confirm_09/outputs/swap.md) helped separate a preference for a letter from a response to its location.

In [Study 10](runs/2026-12-12_nle_causal_10/README.md), adding a fixed vector at layer 24 led to more first moves toward the goal, and also more moves in the opposite direction. [Study 11](runs/2026-12-12_nle_arrival_11/README.md) let the agent take both steps. It reached the target **0 times in 48 attempts** with the vector and **0 times in 48** with its values shuffled.

[Study 12](runs/2026-12-12_nle_readout_12/README.md) placed the targets on adjacent sides of the agent. Comparing scores from two requests helped us identify the correct direction after the fact. To see what the agent could do during play, we also gave it a table of coordinates.

## Find the records

| Task | Start here |
|---|---|
| Trace the six early questions to their data | [Evidence by question](reports/README.md) |
| Find one experiment, its controls and its results | [Twelve studies and earlier pilots](runs/README.md) · [Status records](status.json) |
| Separate proposed work from completed tests | [Fifteen questions](protocols/README.md) · [Pilot rules](configs/README.md) |
| Inspect screens, tool requests and actions | [Data guide](data/README.md) · [Imported file hashes](inventory.json) |
| Recheck early traces or compare past code | [Offline checks](scripts/README.md) · [Archived skill versions](frozen/README.md) |

We put the markers on floor tiles in NetHack. An arrival means reaching the requested tile within the allowed moves. Winning a full game also requires exploration and survival over many turns.
