# Did all three runs finish after switching to MetricX?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**C, D and F all completed training.** The [queue result](result.json) says `analysis_status: PENDING` because analysis was still outstanding when training ended. Subsequent reports cover the same 200 development items.

| Training method | Selected group | COMET | BLEU | chrF |
|---|---:|---:|---:|---:|
| [C · Supervised training followed by GRPO](../metricx-grpo-c-20260923/README.md) | 500 | 0.83159 | 43.13 | 52.76 |
| [D · Same starting point with a diversity reward](../metricx-grpo-d-20260923/README.md) | 1,003 | 0.83365 | 43.76 | 53.83 |
| [F · GRPO from the original Qwen](../metricx-grpo-f-20260923/README.md) | 1,003 | 0.83053 | 42.62 | 53.25 |

After preliminary checks, we restarted C and D independently from the same supervised checkpoint and F from the original Qwen model. Each run produced four translations for each of 1,003 sources. We chose the checkpoint with the lowest mean MetricX score on the same 200 validation items shown here. The [later tests](../README.md) compared systems on separate texts.

## Supporting files

[events.jsonl](events.jsonl) · [plan.json](plan.json) · [run_metricx_queue.py](run_metricx_queue.py) · [state.json](state.json)

[Back to reports](../README.md)
