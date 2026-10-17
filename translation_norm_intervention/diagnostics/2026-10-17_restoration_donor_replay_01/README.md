# Independent clean-donor replay

English | [中文](README_ZH.md)

Completed 60 clean prefills, zero generated tokens, 5,917 checks PASS. Every donor matches fresh clean replay; first logits match the restoration parent and original primary 1.5B baselines. The replay plan was committed before parent inference; parent raw-file identities were bound after completion and before replay.

| File / folder | Evidence |
|---|---|
| [frozen/](frozen/protocol.json) | Frozen protocol, code, input identities and [predeclared plan](frozen/predeclared-plan.json) |
| [summary.json](summary.json) | Check outcome and scope |
| [results.jsonl](results.jsonl) | Per-case clean-prefill receipts |
| [status.json](status.json) | Actual completion |
| [runtime.json](runtime.json) | Runtime; no decoding |
| [technical-checks.json](technical-checks.json) / [JSONL](technical-checks.jsonl) | Individual checks |
| [arrays/](arrays/README.md) | Local-only replay arrays |
| [run.log](run.log) | Closed execution log |
| [run-manifest.json](run-manifest.json) | Frozen inputs and final output hashes |

[Final closed-log sealing note](../../extension_reports/2026-10-17/donor-manifest-finalization.json). These are not 60 new translation samples.
