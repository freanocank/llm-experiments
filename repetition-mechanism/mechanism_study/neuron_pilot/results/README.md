# Checking candidate lists by test case

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

In each filename, shots is the example count in the held-out case and k is the number of selected units. Match both values to the loop trials and chat checks.

**Review original answers and discovery data**

[baselines.jsonl](baselines.jsonl) · [discovery.jsonl](discovery.jsonl)

**Compare loop and chat outcomes**

[loop_trials.jsonl](loop_trials.jsonl) · [chat_trials.jsonl](chat_trials.jsonl)

**Inspect settings and execution**

[run_manifest.json](run_manifest.json) · [status.json](status.json) · [run.log](run.log)

**Held-out case with 0 examples**

[qwen7b_instruct_plain__craft__shots0__k128__selection.json](qwen7b_instruct_plain__craft__shots0__k128__selection.json) · [qwen7b_instruct_plain__craft__shots0__k1024__selection.json](qwen7b_instruct_plain__craft__shots0__k1024__selection.json)

**Held-out case with 1 example**

[qwen7b_instruct_plain__craft__shots1__k128__selection.json](qwen7b_instruct_plain__craft__shots1__k128__selection.json) · [qwen7b_instruct_plain__craft__shots1__k1024__selection.json](qwen7b_instruct_plain__craft__shots1__k1024__selection.json)

**Held-out case with 8 examples**

[qwen7b_instruct_plain__craft__shots8__k128__selection.json](qwen7b_instruct_plain__craft__shots8__k128__selection.json) · [qwen7b_instruct_plain__craft__shots8__k1024__selection.json](qwen7b_instruct_plain__craft__shots8__k1024__selection.json)

[Back to the parent guide](../README.md)
