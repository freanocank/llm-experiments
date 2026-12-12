# Why did the first GRPO queue stop?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

On 22 September 2026, run `2026-09-22_grpo_c_02` stopped at group 216 when a candidate translation exceeded COMET’s input limit. The [last event](events.jsonl) records exit code 1. The [result file](result.json) still says `manifest running` because the manifest had yet to reflect the failure.

The [plan](plan.json) allowed two concurrent GPU tasks, with short checks before formal C, D and F training. This folder preserves the failed attempt. The Chinese notes explain [numerical consistency](../../docs/11-GRPO执行与数值记录.md) and [scoring limits](../../docs/12-COMET长度限制与停止记录.md). See [MetricX training](../metricx-queue-20260922/README.md) for the later completed runs.

## Supporting files

[failure.txt](failure.txt) · [power-control.json](power-control.json) · [state.json](state.json)

[Back to reports](../README.md)
