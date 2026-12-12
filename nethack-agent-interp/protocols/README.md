# The original fifteen research questions

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The numbers below give the original research order. Some questions have only a draft. Others share data. See the run list for completed experiments.

| No. | Topic | Question |
|---|---|---|
| 01 | Perception | Can the agent read an ASCII map? |
| 02 | Perception | Does its action follow a mirrored exit? |
| 03 | Perception | Does the model encode a spatial map? |
| 04 | Action | What triggers search after a collision? |
| 05 | Action | Which layers causally affect this choice? |
| 06 | Action | Can correct recognition coexist with a wrong move? |
| 07 | Memory | Does it retain trap locations? |
| 08 | Memory | Can it detect a loop? |
| 09 | Memory | Does feedback from a death change a later attempt? |
| 10 | Agent context | Does skill advice drive the choice? |
| 11 | Agent context | Which cue wins when a tool contradicts the map? |
| 12 | Agent context | How do model size and harness interact? |
| 13 | Agent context | What changes at a player handoff? |
| 14 | Transfer | Can an intervention shift caution versus exploration? |
| 15 | Transfer | Does the effect generalize to longer games on unseen maps? |

The [mirror pilot](../runs/2026-12-12_qwen35_4b_mirror_01/README.md) passed just one pair and needed three of four to continue. The [search protocol](search.md) records the proposal at the time.

[Six early questions and evidence](../reports/README.md) · [Twelve later engine studies](../runs/README.md)
