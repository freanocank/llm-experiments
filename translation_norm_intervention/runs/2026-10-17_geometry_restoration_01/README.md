# Does restoring the vector bring back the word?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Restoring the full vector at the source word brought back all 60 original answers under both settings. Restoring just length left 8 and 4 differences. Restoring direction left 11 and 12, respectively. Results changed when we intervened at the end of the prompt.

Counts are in order of layer 7 × 0.5, then layer 3 × 2. The 1,068 records cover 60 baselines, 960 local restorations and 48 final-layer controls. There were 24,020 checks. [An independent replay](../../diagnostics/2026-10-17_restoration_donor_replay_01/README.md) verified the replacement vectors.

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
