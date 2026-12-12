# What happened to the v4 penalty for long outputs?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

On 22 September 2026 we considered giving any translation that exceeded COMET’s input limit a total reward of −1. We withdrew the proposal because exceeding the scorer’s limit tells us little about translation quality.

We tested 21 groups each in C and D. None triggered the penalty, and we stopped before the full training runs. See the [result](result.json), [event log](events.jsonl) and [capacity analysis in Chinese](../../docs/12-COMET长度限制与停止记录.md). Later work saved candidates before scoring and tested [full-input coverage](../metricx-preflight-20260922/README.md).

## Supporting files

[failure.txt](failure.txt) · [plan.json](plan.json) · [power-control.json](power-control.json) · [state.json](state.json)

[Back to reports](../README.md)
