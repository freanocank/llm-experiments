# What changed in full sentences?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

14 of 24 sentences changed at layer 7 × 0.5 and 11 at layer 3 × 2. Rephrasing a description of palm leaves and changing a date into an apple each counted once. Only the latter example replaced the fruit.

We relocated the source word after removing brackets and allowed up to 96 output tokens. The 276 records cover 60 baselines, 120 target interventions and 96 position controls. There were 3,044 checks.

The study reused 60 sentences without independent blind ratings. [Compare the follow-ups](../../extension_reports/2026-10-17/README.md).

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
