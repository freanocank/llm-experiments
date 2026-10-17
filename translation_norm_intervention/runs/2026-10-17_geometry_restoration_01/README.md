# 1.5B norm/direction restoration

English | [中文](README_ZH.md)

Completed 1,068 condition records; 24,020 independent numerical/design checks passed. The same 60 exposed synthetic sentences are reused, not a fresh holdout. No independent human blind review or consistent quality-gain claim.

[Joint interpretation](../../extension_reports/2026-10-17/README.md)

| Direct child | Contents |
|---|---|
| [frozen/](frozen/protocol.json) | Pre-inference protocol, code, cases, model identity and positions |
| [results.jsonl](results.jsonl) | Raw outputs, scores and hook records |
| [status.json](status.json) | Actual completion counts and time |
| [runtime.json](runtime.json) | Runtime, decoding and FP32-computation receipt |
| [taskability.json](taskability.json) | Exploratory task-form gate; no correctness filtering |
| [technical-checks.json / .jsonl](technical-checks.json) | In-run numerical gates and cache checks |
| [independent-audit.json](independent-audit.json) | Independent design, tokenizer, first-logit and restoration checks |
| [analysis_v1/](analysis_v1/README.md) | Sealed descriptive tables, complete output-review export and PNG/SVG plots |
| [arrays/](arrays/README.md) | Local logits/restoration vectors, excluded from Git |
| [technical-arrays/](technical-arrays/README.md) | Local cached/full-recomputation arrays |
| [run.log](run.log) | Complete execution log |
| [audit.log](audit.log) | Independent audit log |
| [run-manifest.json](run-manifest.json) | Frozen-input and final-output sizes/SHA-256 |
