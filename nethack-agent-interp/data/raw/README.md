# What did the player see?


[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

To find one of the 25 `nethack_*.log` files, look up the session ID in the [index](../sessions.csv). The September handoff has two entries. The [handoff screen](state-3013.txt) shows what the next player inherited.

For the December game, compare the [screen at game time 1031](state-1031.txt) with the [request trace](trace-1031.jsonl). The trace pairs requests with what the agent saw before and after them. On the last screen, `Turn 1069` counts steps in the skill and `Moves:1031` shows the game clock.

These files preserve text. Replaying the exact game would require the engine state. Studying what the original model computed internally would require activations that the logs never recorded.
