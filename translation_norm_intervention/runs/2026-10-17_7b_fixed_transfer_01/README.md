# Both 7B validation changes at the target word involved palm

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

At the target word, each of the two settings selected on 1.5B changed one of the 24 former validation outputs. 棕榈 became 棕榈树 (palm tree), and 手掌 became 掌心 (palm of the hand). Both kept the same sense. These two settings cannot tell us how the models compare across layers.

60 baselines, 120 target changes and 96 changes at other positions produced 276 records. A separate program ran 5,468 checks.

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
