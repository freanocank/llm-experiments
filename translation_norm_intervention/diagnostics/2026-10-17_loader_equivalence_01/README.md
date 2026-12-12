# Does using less memory change scores?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

To save memory we converted weights to FP32 only when the model needed them. Would that change the scores? We ran a second process that converted all the weights before starting.

On 1.5B, the two methods gave identical records and first-token scores in **nine comparisons**. Each of three examples ran unchanged, with the vector halved at layer 7 and with it doubled at layer 3. The [artifact register](../../../.project/artifacts/local-artifacts.json) lists both sets of local score arrays. On 7B we used the on-demand method alone.

[Summary](summary.json) · [Protocol](frozen/protocol.json) · [Standard loader](reference.jsonl) · [On-demand conversion](streamed.jsonl)

[Reference runtime](reference-runtime.json) · [Streaming runtime](streamed-runtime.json) · [Reference log](reference.log) · [Streaming log](streamed.log)

[Status](status.json) · [Manifest](run-manifest.json)

[All diagnostics](../README.md)
