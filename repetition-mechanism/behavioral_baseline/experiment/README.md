# From a table row to the complete answer

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Choose a model, word, format and example count in the table, then find the matching generation in observations.jsonl. The limit of 1,024 applies to new tokens.

## How do the older handoff paths map to the current files?

The handoff preserves earlier working paths. Here is how to follow one answer today.

1. The [archive of all 52 records](../evidence_package_20260919/全部记录_完整输入输出.md) numbers the example-count study A01–A24, earlier long generations B01–B08 and short prefixes C01–C20. The later system-message study uses A and B for input formats instead.
2. Instruct answering *craft* in plain text with eight examples is [A07](../evidence_package_20260919/records/A07/完整证据.md). It matches the earlier [B03](../evidence_package_20260919/records/B03/完整证据.md) token for token. Its chat counterpart is [A10](../evidence_package_20260919/records/A10/完整证据.md).
3. Match model, format, word and example count to the [internal measurements](../../mechanism_study/analysis/README.md). The original records show what was generated. Internal states were computed separately later.

## Source files

**Compare the 24 responses and check the counts**

[results_table.md](results_table.md) · [observations.jsonl](observations.jsonl) · [metrics.json](metrics.json)

**Compare the plan with the preserved inputs**

[plan.json](plan.json) · [frozen/](frozen/)

**Inspect input preparation, generation and analysis**

[prepare.py](prepare.py) · [run.py](run.py) · [analyze.py](analyze.py)

**Check execution, validation and model release**

[status.json](status.json) · [validation.json](validation.json) · [run.log](run.log) · [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json)

**See how the mechanism study reused these answers**

[HANDOFF_TO_MECHANISM.md](HANDOFF_TO_MECHANISM.md)

[Back to the parent guide](../README.md)
