# What happened after token 32?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The limit was raised to 1,024 tokens on six earlier craft and support examples. At each step the model took the highest-scoring token. It could still stop by emitting its own end marker.

For support, Qwen7B Base with plain text stopped after 146 tokens. For craft it hit the limit. With the Instruct chat template both answers stopped at two tokens including the end marker. Compare the [recorded lengths](../article_factorial_20260918/REPORT.md) with the actual text below. The six selected examples cannot estimate how often this happens.

### Read the six answers

[observations.jsonl](observations.jsonl)

### Input selection and decoding

[code](code/README.md) · [frozen](frozen) · [plan.json](plan.json)

### Run progress

[run.log](run.log) · [status.json](status.json)
