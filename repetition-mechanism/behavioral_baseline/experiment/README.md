# Finding one answer in the archive

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The *craft* example with eight demonstrations appears under several IDs. Start with [A07](../evidence_package_20260919/records/A07/完整证据.md), the Instruct answer in plain text. It matches the earlier [B03](../evidence_package_20260919/records/B03/完整证据.md) token for token. [A10](../evidence_package_20260919/records/A10/完整证据.md) shows what happened when we put the same task into chat.

## Why are there 52 records for a 24-response study?

| IDs in the [archive](../evidence_package_20260919/全部记录_完整输入输出.md) | What they contain |
|---|---|
| A01–A24 | The experiment varying the number of examples |
| B01–B08 | Earlier long answers with eight examples |
| C01–C20 | Short continuations saved during earlier comparisons |

The later [system-message study](../docs/README.md) reused the letters A and B to label input formats. To trace an answer across studies, match the model, word, format and number of examples.

## From the original output to the model's internal state

- [Results table](results_table.md) · [Original generations](observations.jsonl) · [Calculated metrics](metrics.json)
- [Design](plan.json) · [Inputs and code saved before the run](frozen/) · [Preparation](prepare.py) · [Generation](run.py) · [Analysis](analyze.py)
- [Execution log](run.log) · [Status](status.json) · [Validation](validation.json) · [Model cleanup](INFERENCE_RELEASED.json)

The [handoff note](HANDOFF_TO_MECHANISM.md) uses the directory names in effect at the time. The [internal measurements](../../mechanism_study/analysis/README.md) came from later computations on the same cases.

[Behavioral study](../README.md)
