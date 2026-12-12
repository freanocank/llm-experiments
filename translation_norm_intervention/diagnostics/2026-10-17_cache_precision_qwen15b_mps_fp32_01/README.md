# 1.5B with FP32 on MPS

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The 1.5B model stopped loading on the Mac GPU with exit code 139. The [7B attempt](../2026-10-17_cache_precision_fp32_01/README.md) had ended with the same code. Neither log identified the cause, and neither run produced a score.

We returned to the CPU for the next 1.5B run.

[Plan](protocol.json) · [Reason for stopping](failure.json)

[All diagnostics](../README.md)
