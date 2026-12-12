# Which data did the six early questions use?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

These six questions follow the early article sequence. **Questions 2 and 3 share 80 decisions.** One asks whether accurate directions help, the other what happens when they conflict with the map. Question 5 reuses the eight maps from Question 1.

The [twelve later experiments in the game engine](../runs/README.md) have separate numbers. To trace decisions to actual destinations, see the [comparison of studies 10–12 in Chinese](2026-12-12_studies_10_12.md).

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
