# What happened after token 32?

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

We revisited six responses to *craft* and *support* with a longer limit of 1,024 tokens. At each step the model chose the highest-scoring token. An end marker could stop the response early.

On plain text, Qwen2.5-7B Base stopped after 146 tokens for *support* and ran to the limit for *craft*. With the Instruct model and the chat template, each answer took two tokens including the end marker.

Compare the [recorded lengths](../article_factorial_20260918/REPORT.md) with the actual responses below. These six examples show what the model continued writing. For the frequency of stopping within 32 tokens, use the larger comparison in the first table of that report.

### Read the six answers

[observations.jsonl](observations.jsonl)

### Input selection and decoding

[code](code/README.md) · [frozen](frozen) · [plan.json](plan.json)

### Run progress

[run.log](run.log) · [status.json](status.json)
