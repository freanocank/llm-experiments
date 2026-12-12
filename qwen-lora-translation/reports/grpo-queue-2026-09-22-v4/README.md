# What happened to the v4 penalty for long outputs?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

22 September 2026. Version 4 considered assigning a total reward of −1 whenever COMET could not score a candidate in full. Exceeding the scorer’s input limit tells us little about the quality of the translation. The proposal was withdrawn.

C and D each ran 21 short-test groups. No candidate triggered the penalty. Formal v4 training never started. See the [result](result.json), [event log](events.jsonl) and [capacity analysis in Chinese](../../docs/12-COMET长度限制与停止记录.md). Later work saved candidates before scoring and tested [full-input coverage](../metricx-preflight-20260922/README.md).

## Supporting files

[failure.txt](failure.txt) · [plan.json](plan.json) · [power-control.json](power-control.json) · [state.json](state.json)

[Back to reports](../README.md)
