# The original fifteen research questions

[English](README.md) | [中文](README_ZH.md) · [NetHack](../README.md) / `protocols/`

<!-- directory-readme: v1 -->

These questions guided the original plan. For example, an agent might correctly point to a trap and still walk into it. Questions 6 and 7 ask how we could tell a bad decision from a lapse in memory.

Some ideas stayed at the planning stage. Others led to several experiments. The [run list](../runs/README.md) gives the completed studies in their own order.

| No. | Topic | Question |
|---|---|---|
| 01 | Perception | Can the agent read an ASCII map? |
| 02 | Perception | If we mirror the map, does the agent follow the exit to the other side? |
| 03 | Perception | Can we recover the layout from the model’s internal activations? |
| 04 | Action | When does the agent search after walking into a wall? |
| 05 | Action | At which layers does changing an activation change that decision? |
| 06 | Action | Can the agent identify a hazard and still move toward it? |
| 07 | Memory | Does it remember a trap after it leaves the screen? |
| 08 | Memory | Does it notice when it keeps returning to the same square? |
| 09 | Memory | Does learning how it died change its next attempt? |
| 10 | Agent context | How often does the agent follow the skill’s suggested move? |
| 11 | Agent context | Which cue wins when a tool contradicts the map? |
| 12 | Agent context | Does the effect of changing the agent software depend on model size? |
| 13 | Agent context | What information does a new player use when taking over a game? |
| 14 | Transfer | Can we make the agent explore more or play more cautiously? |
| 15 | Transfer | Does the effect generalize to longer games on unseen maps? |

The [mirror pilot](../runs/2026-12-12_qwen35_4b_mirror_01/README.md) ended after the agent got both maps right in only one of four pairs. The plan required three. The [search protocol](search.md) describes how to investigate question 4.

[Six early questions and evidence](../reports/README.md) · [Twelve later engine studies](../runs/README.md)
