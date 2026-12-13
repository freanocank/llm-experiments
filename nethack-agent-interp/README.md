# What guides a NetHack agent’s first move?

[English](README.md) | [中文](README_ZH.md) · [Repository home](../README.md) · `nethack-agent-interp/`

<!-- directory-readme: v1 -->

Which changes Qwen3.5-4B’s first move more often, a new target or a new way to describe the same coordinate rule?

Across [24 rooms](runs/2026-12-12_nle_confirm_09/README.md), **rewording the rule changed 47 of 48 moves. Switching targets changed 5 of 48.** We tested each change twice per room. Sometimes both moves were wrong.

## Project directory

- **Results**  [`reports/`](reports/README.md) pairs questions with findings. [`runs/`](runs/README.md) covers the pilots and twelve engine studies. See studies 9–12 for where the agent ended up.
- **Game records**  [`data/`](data/README.md) holds screens, tool requests, prompts and the [session index](data/sessions.csv).
- **Design**  [`protocols/`](protocols/README.md) lists fifteen questions. [`configs/`](configs/README.md) explains why the mirror test stopped at eight maps.
- **Replay**  [`scripts/`](scripts/README.md) explains offline checks. [`frozen/`](frozen/README.md) holds earlier skill versions.

## Six choices in one room

In room v00, A is due north and B is due south. Each request starts from the same square. The table shows the agent’s first move.

| Text beside the map, translated from Chinese | Asked for A | Asked for B |
|---|---|---|
| Moving east increases x | East | East |
| Moving west decreases x | West | West |
| Letters mark locations | North | South |

The first two sentences describe the same rule. Rewording it made the agent switch from one wrong move to another. With a sentence about the labels, the agent picked the right direction for each target.

## From scores to the final square

- **Did the agent notice the new target?** North and south could change places in the rankings even when east still scored highest. [Swapping A and B on the map](runs/2026-12-12_nle_confirm_09/outputs/swap.md) helped distinguish a preference for a letter from a response to its location.
- **Could we change the first move?** In [study 10](runs/2026-12-12_nle_causal_10/README.md), adding a fixed vector at layer 24 increased correct first moves from 3 to 31 out of 192. Moves in the opposite direction also rose, from 0 to 17.
- **Did it arrive?** [Study 11](runs/2026-12-12_nle_arrival_11/README.md) used new prompts in the same rooms. In 48 attempts with the vector and 48 with its entries shuffled, the agent never reached the target tile in two steps.
- **What if the targets are on adjacent sides?** In [study 12](runs/2026-12-12_nle_readout_12/README.md), comparing scores from two requests after the fact identified 194 of 384 correct directions. The model originally chose 106. In [separate trials in the game](runs/2026-12-12_nle_readout_12/outputs/coord_check.md), the agent reached 22 of 48 targets in two moves with an accurate coordinate table.

[`status.json`](status.json) records the status of each study. [`inventory.json`](inventory.json) lists the hashes of imported files.
