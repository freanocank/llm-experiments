# 指令版的预测和状态替换

[English](README.md) | 中文

<!-- directory-readme: v1 -->

用同一条回答的编号对照输入和测量值。文件名中的 shots 表示翻译示例数，循环历史的份数另算。向量清单只列文件信息。

**查自然回答与指定译词的预测**

[observations.jsonl](observations.jsonl)

**查循环输入和历史长度对照**

[loop_inputs.jsonl](loop_inputs.jsonl) · [loop_history.jsonl](loop_history.jsonl)

**核对运行条件、状态和向量清单**

[run_manifest.json](run_manifest.json) · [status.json](status.json) · [vector_manifest.json](vector_manifest.json)

**比较原状态、指定替换与实际续写**

[patch_baselines.jsonl](patch_baselines.jsonl) · [patch_design.jsonl](patch_design.jsonl) · [patches.jsonl](patches.jsonl)

[返回上一级](../README_ZH.md)
