# 按测试案例核查候选名单

[English](README.md) | 中文

<!-- directory-readme: v1 -->

名单中的 shots 是留作检验的那道题的示例数，k 是候选数。按这两个值找到名单后，再对照循环干预和聊天回答。

**看未干预的回答和筛选记录**

[baselines.jsonl](baselines.jsonl) · [discovery.jsonl](discovery.jsonl)

**对照干预后的循环与聊天任务**

[loop_trials.jsonl](loop_trials.jsonl) · [chat_trials.jsonl](chat_trials.jsonl)

**查运行设置和进度**

[run_manifest.json](run_manifest.json) · [status.json](status.json) · [run.log](run.log)

**留出 0 个示例的案例**

[qwen7b_instruct_plain__craft__shots0__k128__selection.json](qwen7b_instruct_plain__craft__shots0__k128__selection.json) · [qwen7b_instruct_plain__craft__shots0__k1024__selection.json](qwen7b_instruct_plain__craft__shots0__k1024__selection.json)

**留出 1 个示例的案例**

[qwen7b_instruct_plain__craft__shots1__k128__selection.json](qwen7b_instruct_plain__craft__shots1__k128__selection.json) · [qwen7b_instruct_plain__craft__shots1__k1024__selection.json](qwen7b_instruct_plain__craft__shots1__k1024__selection.json)

**留出 8 个示例的案例**

[qwen7b_instruct_plain__craft__shots8__k128__selection.json](qwen7b_instruct_plain__craft__shots8__k128__selection.json) · [qwen7b_instruct_plain__craft__shots8__k1024__selection.json](qwen7b_instruct_plain__craft__shots8__k1024__selection.json)

[返回上一级](../README_ZH.md)
