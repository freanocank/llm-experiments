# Why repeat a run that finished?

[English](README.md) | [中文](README_ZH.md) · [All seven runs](../README.md)

<!-- directory-readme: v1 -->

*The river overflowed and flooded the bank.* When we asked for the last word in Chinese, the model answered `bank`. On a sentence about opening a savings account it answered `visited`. Before we changed anything inside the model, **42 of 60 answers contained no Chinese characters**. Only 12 matched a translation on the list, including 4 of the 24 validation answers.

How could the run still pass [19,602 checks](independent-validation-v1.json)? Those checks covered the design and calculations in 1,782 records. For example, a cached calculation and a fresh one can agree perfectly when the answer is `bank`. To compare Chinese word choices we first needed a prompt that reliably elicited a Chinese word.

- Compare the [outputs](https://raw.githubusercontent.com/freanocank/llm-experiments/refs/heads/main/translation_norm_intervention/runs/2026-10-17_radial_qwen15b_cpu_fp32_02/results.jsonl) ([file page](results.jsonl)) with the [language review](task-review-v2.json).
- [Version 1](analysis_v1/README.md) contains the initial statistics. [Version 2](analysis_v2/README.md) adds language checks and fixes figure labels while keeping those statistics.
- The [next experiment](../2026-10-17_radial_marked_cpu_fp32_03/README.md) marked the word with brackets and changed the validation words. Both changes could affect the outcome.

[`frozen/`](frozen/) holds the [protocol](frozen/protocol.json) and [test sentences](frozen/cases.jsonl). [`traces/`](traces/) contains 12 traces of vector scaling at layer 15.
