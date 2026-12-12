# The first 1.5B run stopped after 22 records

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The first example passed the numerical checks. We stopped after 22 records to test another computing setup. [Loading on MPS](../../diagnostics/2026-10-17_cache_precision_qwen15b_mps_fp32_01/README.md) then failed. The [next CPU run](../2026-10-17_radial_qwen15b_cpu_fp32_02/README.md) started over, so adding these records to it would count some work twice.

[Reason for stopping](status.json) · [Partial outputs](results.jsonl) · [Manifest](run-manifest.json)
