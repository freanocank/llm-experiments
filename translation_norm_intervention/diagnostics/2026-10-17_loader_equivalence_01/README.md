# Does using less memory change scores?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Three 1.5B examples with three settings each gave nine matching pairs. All records and every first-token score agreed. This direct comparison did not run on 7B.

Separate processes converted weights to FP32 either up front or as needed. Both tested the baseline, layer 7 × 0.5 and layer 3 × 2. The [artifact register](../../../.project/artifacts/local-artifacts.json) lists both local score arrays.

[Summary](summary.json) · [Protocol](frozen/protocol.json) · [Standard loader](reference.jsonl) · [On-demand conversion](streamed.jsonl)

[Reference runtime](reference-runtime.json) · [Streaming runtime](streamed-runtime.json) · [Reference log](reference.log) · [Streaming log](streamed.log)

[Status](status.json) · [Manifest](run-manifest.json)

[All diagnostics](../README.md)
