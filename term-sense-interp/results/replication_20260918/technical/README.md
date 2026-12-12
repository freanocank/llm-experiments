# Did copying a state back into place change anything?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

In this two-input test the program reproduced the original candidate gap and the top choice. Copying a state back into its own position left both the gap and generated answer unchanged. This checks the implementation before the [five-setting comparison](../runs/README.md).

### Inputs and outputs

[qwen7b_smoke_inputs.jsonl](qwen7b_smoke_inputs.jsonl) · [qwen7b_smoke_v1.jsonl](qwen7b_smoke_v1.jsonl)

### Checks and settings

[qwen7b_smoke_v1.checks.json](qwen7b_smoke_v1.checks.json) · [qwen7b_smoke_v1.run.json](qwen7b_smoke_v1.run.json) · [qwen7b_smoke_v1.status.json](qwen7b_smoke_v1.status.json)
