# Did all three runs finish after switching to MetricX?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**C, D and F all completed training.** The [queue result](result.json) says `analysis_status: PENDING` because analysis was still outstanding when training ended. Subsequent reports cover the same 200 development items.

| Training method | Selected group | COMET | BLEU | chrF |
|---|---:|---:|---:|---:|
| [C · Supervised training followed by GRPO](../metricx-grpo-c-20260923/README.md) | 500 | 0.83159 | 43.13 | 52.76 |
| [D · Same starting point with a diversity reward](../metricx-grpo-d-20260923/README.md) | 1,003 | 0.83365 | 43.76 | 53.83 |
| [F · GRPO from the original Qwen](../metricx-grpo-f-20260923/README.md) | 1,003 | 0.83053 | 42.62 | 53.25 |

After short checks each run restarted from its designated model. C and D independently used the same supervised checkpoint. Each run processed 1,003 source texts with four translations per source. The lowest validation mean MetricX determined which checkpoint to evaluate. These items influenced selection. See [later tests](../README.md) for separate comparisons.

## Supporting files

[events.jsonl](events.jsonl) · [plan.json](plan.json) · [run_metricx_queue.py](run_metricx_queue.py) · [state.json](state.json)

[Back to reports](../README.md)
