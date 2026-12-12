# Did copying a state back into place change anything?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The program reproduced the original difference between the two candidate scores and the top choice for the next token. Putting the original vector back in place left both the score difference and the full response unchanged. We used two inputs for this check before making the [comparison across five settings](../runs/README.md).

### Inputs and outputs

[qwen7b_smoke_inputs.jsonl](qwen7b_smoke_inputs.jsonl) · [qwen7b_smoke_v1.jsonl](qwen7b_smoke_v1.jsonl)

### Checks and settings

[qwen7b_smoke_v1.checks.json](qwen7b_smoke_v1.checks.json) · [qwen7b_smoke_v1.run.json](qwen7b_smoke_v1.run.json) · [qwen7b_smoke_v1.status.json](qwen7b_smoke_v1.status.json)
