# How do the paired prompts differ?


[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**Mirror maps.** In each of the [eight maps](directions.jsonl), only one of the four squares next to the player is open. Pairing a map with its reflection gives four tests of whether the agent follows the opening. Only the evaluator sees the [answer key](directions-key.json).

**Taking over a game.** Compare [A](handoff-A.txt) with [B](handoff-B.txt) to see the change in the route hint. Compare [C](handoff-C.txt) with [D](handoff-D.txt) to see the change in recent movement history. The mirror pilot ended before the agent tried these prompts.

**Avoiding a trap.** The [earlier task](trap-task.txt) asks for a single move toward (38,19). A trap lies at (37,19). Start with the [full screen](trap-k.txt), then see what remains after [removing the warning](trap-p.txt), [also removing the map symbol](trap-t.txt) and [labeling the square as floor](trap-m.txt).
