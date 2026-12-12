# Moving vocabulary computation to CPU

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We stopped the process while it waited for a device transfer, before scoring began.

This setup used the CPU to compute vocabulary scores. The program created the results file at startup, so the file exists even though it has no scored rows.

[Plan](protocol.json) · [Records](results.jsonl) · [Reason for stopping](failure.json)

[All diagnostics](../README.md)
