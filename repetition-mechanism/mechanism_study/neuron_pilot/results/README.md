# Which units changed the wording?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The only change among the six candidate tests came from the no-example prompt with 1,024 units silenced. In [loop_trials.jsonl](loop_trials.jsonl), find `target_zero` for that selection and compare it with `sham`, the same run without silencing any units. The first 14 tokens still matched the original loop.

The filenames encode the number of translation examples in the held-out prompt (`shots`) and the number of units selected from the other two prompts (`k`).

| Examples in test prompt | 128 units | 1,024 units |
|---|---|---|
| None | [Unit list](qwen7b_instruct_plain__craft__shots0__k128__selection.json) | [Unit list for the changed case](qwen7b_instruct_plain__craft__shots0__k1024__selection.json) |
| One | [Unit list](qwen7b_instruct_plain__craft__shots1__k128__selection.json) | [Unit list](qwen7b_instruct_plain__craft__shots1__k1024__selection.json) |
| Eight | [Unit list](qwen7b_instruct_plain__craft__shots8__k128__selection.json) | [Unit list](qwen7b_instruct_plain__craft__shots8__k1024__selection.json) |

Each selection had eight conditions. One silenced the chosen units, one left them alone, three silenced random units and three applied random changes of a prescribed size. That gives 48 loop trials. Repeating the same conditions across six chat prompts gave 288 [chat checks](chat_trials.jsonl).

- [Original outputs](baselines.jsonl) · [Measurements used to rank units](discovery.jsonl)
- [Run manifest](run_manifest.json) · [Status](status.json) · [Log](run.log)

[Feed-forward unit experiment](../README.md)
