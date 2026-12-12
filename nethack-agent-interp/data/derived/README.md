# From a game log to a single choice


[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

## December · What happened after the agent hit a wall?

The [request trace](../raw/trace-1031.jsonl) follows an unfinished game until the game clock reached 1031. The [summary](audit-1031.json) counts requests and actions. For an individual collision, open the [25 recorded events](collisions.csv) and check which directions the skill listed and whether the agent searched next.

To see how the skill itself affected a route, the [replay](replay-1031.json) compares different versions on the same screen. One comparison removes a trap from the skill’s memory and recalculates the route.

## September · What did the next player do?

The [29 submissions](handoff-batches.jsonl) contain 36 commands. The [decision table](handoff-decisions.csv) puts the skill’s suggestion beside the commands the player sent and the game’s reply. For example, the first submission sends a single command, `goto:57,6`, and the skill’s step counter advances from 3013 to 3016.

For a closer look at one location, [follow the visits to (60,10)](handoff-tile-60-10.csv). The table pairs each visit with the next recorded action.
