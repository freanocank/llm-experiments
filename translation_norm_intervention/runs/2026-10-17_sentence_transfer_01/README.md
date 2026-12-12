# From leaves to fruit

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Halving the vector at the target word changed 叶片 to 叶子 in a sentence about a palm tree. Both mean leaves. In another sentence, doubling the vector changed a date into an apple.

We counted each sentence once per setting, whether one character or the entire sentence changed. Among the original 24 validation sentences, 14 changed when we halved the vector at layer 7 and 11 when we doubled it at layer 3.

## Records and checks

We removed the brackets, found each target word’s new token position and allowed up to 96 output tokens. The 276 records include 60 baselines, 120 interventions at the target and 96 at other positions. There were 3,044 checks.

[Which sentences did the studies share?](../../extension_reports/2026-10-17/README.md)

| Purpose | Files |
| --- | --- |
| Translations and figures | [analysis_v1](analysis_v1/README.md) |
| Original methods and inputs | [frozen/protocol.json](frozen/protocol.json) |
| Individual answers, scores and intervention sites | [results.jsonl](results.jsonl) |
| Answer format checks on 36 sentences | [taskability.json](taskability.json) |
| Counts and runtime environment | [status.json](status.json) · [runtime.json](runtime.json) |
| Numerical and cache checks, summary and details | [technical-checks.json](technical-checks.json) · [technical-checks.jsonl](technical-checks.jsonl) |
| Independent programmatic checks of design and arithmetic | [independent-audit.json](independent-audit.json) |
| Two sets of arrays held locally | [arrays](arrays/README.md) · [technical-arrays](technical-arrays/README.md) |
| Execution log, audit log and file hashes | [run.log](run.log) · [audit.log](audit.log) · [run-manifest.json](run-manifest.json) |
