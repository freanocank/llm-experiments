# GRPO execution queue

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Two GPU jobs at most. All technical gates precede formal C/D/F runs. Failures stop the queue. Final test is excluded.

- [plan.json](plan.json) — Frozen source hashes and scope.
- [state.json](state.json) — Live job state.
- [events.jsonl](events.jsonl) — Launch and completion events.

[Parent](../README.md)
