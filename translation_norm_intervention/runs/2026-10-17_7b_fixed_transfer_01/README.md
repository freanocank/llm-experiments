# Two ways 7B rephrased palm

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

When we scaled the target word in 7B, both changes in the 24 validation sentences involved *palm*. We used the two settings chosen on 1.5B.

| Sentence | Original | Change | New answer |
|---|---|---|---|
| A coconut grew at the top of the palm. | 棕榈 | Layer 7 × 0.5 | 棕榈树 |
| The coin rested in her open palm. | 手掌 | Layer 3 × 2 | 掌心 |

The coconut still grew on a tree, and the coin was still in a hand. The wording changed within each sense.

## Records and checks

The 276 records cover 60 baselines, 120 interventions at the target word and 96 at other positions. A separate program ran 5,468 checks.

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
