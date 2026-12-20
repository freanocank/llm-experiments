# Context compaction on a local agent

[中文实验记录](README_ZH.md) · [Interactive results](index.html) · [Pilot estimates](../README.md)

December 15–16, 2026. M5 Pro, 48 GB, oMLX 0.8.6rc2, Qwen4-35B-A3B-Uncensored-oQ4h-mtp and DSH.

At 104,707 input tokens, increasing the prefix cache from 2 to 4 to 6 GiB yielded 38,912, 75,776 and 102,400 cached tokens. Each condition was run twice in a mirrored sequence. Mean time to first text fell from 43.36 to 21.32 to 4.07 seconds. The last pair could share at most 50 complete blocks. The 6 GiB capacity ceiling remains untested.

The agent tasks used 2 GiB throughout. The pilot predicted the lowest steady-state wait near 56,546 tokens. The measured proxy sums main-call waits through first block and all synchronous compaction time, divided by main calls. Wall time includes output generation, tools and client overhead.

| Threshold | Predicted s/call | Observed s/call | Error | Training audit s | Term audit s | Combined s |
|---|---:|---:|---:|---:|---:|---:|
| 57,344 | 11.374 | 21.205 | +86.4% | 316.194 | 447.807 | 764.001 |
| 65,536 | 12.360 | 19.137 | +54.8% | 338.312 | 419.108 | 757.420 |
| 104,857 | 21.776 | 18.724 | −14.0% | 396.477 | 332.719 | 729.196 |

The current 80% setting saved 34.8 seconds across the two finished tasks versus the earliest threshold. The tasks favored different thresholds. Actual next inputs after successful compaction had a median of 60,739 tokens, already above the predicted optimum. Of 26 compaction attempts, 12 failed. Tool scheduling changed the number of main calls. The steady growth model missed these effects.

Six completed sessions scored 18/18 closed-book and 24/24 on final delivery, with six lookups each at review. Intermediate responses scored 0/18 under strict formatting and 18/18 in a secondary content analysis. Two additional 65,536 training sessions were stopped after repeated identical searches before compaction. Subsequent sessions reused the same visible workspace per task with fresh contents. Completion was 6/8 including stops. Timing ranks use only completions, one per task and condition. No reverse replication or longer ceiling probe was run.

Run `python3 -B recompute.py` and `python3 -B analyze.py` offline. See [inputs](keys.json), [cache](cache.json), [agent events](agent.json), [phase timings](phases.json), [stops](stops.json) and [method details and script map](README_ZH.md). Live drivers are archival and require the original isolated workspace.
