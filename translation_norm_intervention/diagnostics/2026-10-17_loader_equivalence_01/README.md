[中文](README_ZH.md)

# FP32 loader equivalence

[Summary / 结果](summary.json): all9paired conditions match exactly across full records and first-logit arrays. Three exploratory cases, clean/L7×0.5/L3×2. This is an implementation control on1.5B, not a translation-quality test. Reference and streamed model processes ran separately. Original raw files and frozen code are retained.


| File / folder | Evidence |
|---|---|
| [frozen/](frozen/protocol.json) | Frozen code, protocol, cases and model identity |
| [reference.jsonl](reference.jsonl), [streamed.jsonl](streamed.jsonl) | Nine full condition records per loader |
| [reference-runtime.json](reference-runtime.json), [streamed-runtime.json](streamed-runtime.json) | Separate model processes |
| [reference.log](reference.log), [streamed.log](streamed.log) | Closed execution logs |
| [summary.json](summary.json) | Exact parity receipt |
| [run-manifest.json](run-manifest.json) | Input/output identities |
| reference.npz / streamed.npz | Local full-logit arrays; [attachment index](../../../.project/artifacts/local-artifacts.json) |
