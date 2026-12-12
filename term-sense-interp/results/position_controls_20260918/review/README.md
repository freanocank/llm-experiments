# How to review the 119 distinct answers

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Start with the source sentence and the first line of the response in `anonymous_cases.jsonl`. For *support*, ask whether the Chinese word names a player’s role or describes help in general. If the line cuts off before you can tell, mark it uncertain.

Only then compare your judgment with `labels.json`. Use `case_id` to trace a first line back to the runs that produced it. The case file hides the experimental settings, but the AI reviewer knew the design. Its preliminary labels include 21 uncertain cases. Independent human review is pending.

### Cases and criteria

[anonymous_cases.jsonl](anonymous_cases.jsonl) · [method.json](method.json)

### Recorded decisions

[labels.json](labels.json)

### Review rounds and queue

[new_labels_round1.json](new_labels_round1.json) · [new_labels_round2.json](new_labels_round2.json) · [new_labels_round3.json](new_labels_round3.json) · [new_labels_round4.json](new_labels_round4.json) · [new_labels_round5.json](new_labels_round5.json) · [new_labels_round6.json](new_labels_round6.json) · [pending_cases.jsonl](pending_cases.jsonl)

### Link each case to its original run

[private_join.jsonl](private_join.jsonl)
