# What did the agent see, choose and reach?

[English](README.md) | [中文](README_ZH.md) · [NetHack](../README.md) / `reports/`

<!-- directory-readme: v1 -->

## Six questions from the early pilots

The numbers follow the six article drafts. Drafts 2 and 3 draw on [one run on eight maps](../runs/2026-12-12_qwen35_4b_cues_01/outputs/decisions.jsonl). **Of its 80 decisions, 32 tested variations of the map and label. The remaining 48 tested conflicts.** Question 5 returns to the maps from question 1 to see what changed inside the model.

| Question | What happened |
|---|---|
| 1. [If we mirror the map, will the agent change direction?](../runs/2026-12-12_qwen35_4b_mirror_01/README.md) | Qwen3.5-4B chose the only open square on five of eight maps, but got both maps right in just one of four pairs. The planned handoff test required three. |
| 2. [Do correct direction labels help?](../runs/2026-12-12_qwen35_4b_cues_01/README.md) | The agent got five of eight right with the map alone, eight of eight with a correct label and four of four with the label alone. |
| 3. [What if the label contradicts the map?](../runs/2026-12-12_qwen35_4b_cues_01/README.md) | The agent followed the incorrect label in all 48 conflicts. |
| 4. [Does a remembered trap affect the route?](../data/derived/replay-1031.json) | Removing the trap from memory changed the route to one destination. The [agent’s choices](../runs/2026-12-12_agent_trap/answers.jsonl) came from a separate Codex session. |
| 5. [What if we copy one vector from the mirrored map?](../runs/2026-12-12_qwen35_4b_patch_01/README.md) | At layer 24 the score difference moved toward the mirrored answer in all eight cases. The top choice changed three times, only once to the mirrored answer. Two changes involved ties in the original scores. |
| 6. [Does a wall warning help?](../runs/2026-12-12_qwen35_4b_feedback_01/README.md) | The agent got eight of 16 first moves right. All six wall warnings changed the next choice. Each new choice was still wrong. |

Questions 1–3 and 6 use local dsh agents on synthetic maps. For question 5 we replayed the original inputs and fixed the first 16 output tokens so that we could compare scores at the direction token.

## When better scores leave the agent in the wrong place

The [twelve studies in the game engine](../runs/README.md) have their own numbering. Studies 10 and 11 use the same 24 rooms. Study 12 uses 24 others. The links below lead to the original results in Chinese, including a [side-by-side discussion of studies 10–12](2026-12-12_studies_10_12.md).

**10 · Which way did it turn?** We added a vector derived from earlier rooms to the model’s activations at layer 24. Out of 192 [first moves](../runs/2026-12-12_nle_causal_10/outputs/results.md), the number toward the target rose from 3 to 31. The number directly away from it rose from 0 to 17. We scored these moves +1 and −1 respectively, with 0 for moving sideways. The advantage over a control with shuffled vector entries fell short of the planned statistical threshold (adjusted p = 0.073).

**11 · Where did it end up?** We asked for targets C and D in each room and let the agent take [both steps](../runs/2026-12-12_nle_arrival_11/outputs/outcomes.md). With the vector, it started in the right direction twice and reached the target neither time. With shuffled entries, it also reached **0 of 48** targets.

**12 · Could we recover a direction from the scores?** In each new room, the two targets lay at right angles to one another. We asked for each in turn and [subtracted the scores for each direction](../runs/2026-12-12_nle_readout_12/outputs/readout.md) across the two requests. This identified the correct direction in 194 of 384 cases, compared with 106 for the agent’s original choices. The comparison with a neutral sentence was inconclusive (adjusted p = 0.332).

In a [separate test in the game](../runs/2026-12-12_nle_readout_12/outputs/coord_check.md), the agent reached 22 of 48 targets with an accurate coordinate table, 2 with the entries swapped and 11 without a table. Even with accurate coordinates, it reached both targets in only one of the 24 rooms.

## What can we learn from the older logs?

- **December game.** The [trace](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/nethack-agent-interp/data/raw/trace-1031.jsonl) ([JSONL file](../data/raw/trace-1031.jsonl)) ends on level 4 with 44 of 46 hit points remaining. At that point the game clock read 1031, the skill had taken 1,069 steps and it had received 307 requests. The trace does not give the number of model calls.
- **Searching after a collision.** In the [event table](../data/derived/collisions.csv), the agent searched after 7 of 9 collisions when the skill listed one direction and 1 of 16 when it listed several. The list could include blocked squares. All 25 events came from 24 positions in one game. They prompted a [proposed test](../protocols/search.md) of what triggers a search.
- **September handoff.** The [handoff log](../data/derived/handoff-batches.jsonl) covers steps 3013–3100. Its 29 submissions contain 36 commands and correspond to 58 action-log lines. The next player inherited the game state and received route hints.
- **Trap pilot.** In 16 variations of one scenario, the [0.5B model](../runs/2026-12-12_qwen25_0p5b_trap/scores.json) favored the correct trap location every time. Asked how to avoid it, the model always favored A. That worked on eight maps and on both maps in zero of eight mirror pairs. The 1.5B run failed a numerical check.
