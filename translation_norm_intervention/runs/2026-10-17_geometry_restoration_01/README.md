# Which part of the vector brings back the original word?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

We changed the length of a vector at the marked word as it entered a layer. As it left that layer, we put back its original length, its direction or both. The table counts how many of the 60 answers still differed from the unmodified model’s answer.

| Restored at source | Still changed after layer 7 × 0.5 | Still changed after layer 3 × 2 |
|---|---:|---:|
| Length | 8/60 | 4/60 |
| Direction | 11/60 | 12/60 |
| Entire vector | 0/60 | 0/60 |

For both settings, restoring length left fewer answers changed than restoring direction did. Restoring both brought back every original answer, including 葡萄 (*grape*) for the fruit *date*. At the end of the prompt, the result depended on the layer.

## Records and checks

The 1,068 records include 60 baselines, 960 tests of where and how to restore a vector and 48 final-layer controls. There were 24,020 checks. [Recomputing the original vectors](../../diagnostics/2026-10-17_restoration_donor_replay_01/README.md) confirmed the replacement values.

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
