# The first 1.5B run stopped after 22 records

[English](README.md) | [中文](README_ZH.md) · [All seven runs](../README.md)

<!-- directory-readme: v1 -->

We paused the CPU run after 22 records to try the Mac GPU. The first example had already passed the numerical checks. [Loading on MPS](../../diagnostics/2026-10-17_cache_precision_qwen15b_mps_fp32_01/README.md) failed before scoring. The [next CPU run](../2026-10-17_radial_qwen15b_cpu_fp32_02/README.md) started again from the first example. Some of these records therefore overlap with the next run.

[Reason for stopping](status.json) · [Partial outputs](results.jsonl) · [Manifest](run-manifest.json)

[`frozen/`](frozen/) holds the [protocol](frozen/protocol.json) and [test sentences](frozen/cases.jsonl). [`traces/`](traces/) contains 2 traces of vector scaling at layer 15.
