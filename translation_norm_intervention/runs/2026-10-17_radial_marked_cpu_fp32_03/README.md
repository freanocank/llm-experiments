# Marked-word residual-norm study — complete

English | [中文](README_ZH.md)

Completed on pinned Qwen2.5-1.5B-Instruct, unquantized CPU FP32: 60 synthetic cases, 1,782 design records and 5,243 forward calls. All 60 clean outputs meet the Chinese-short-answer form proxy; this does not certify meaning. The model remains imperfect, and all baseline errors are retained.

Start with the [interpreted results](analysis_v2/INTERPRETATION.md), then [statistics and figures](analysis_v2/README.md). Scaling changes candidate preferences and some words; these two held-out conditions do not establish consistent improvement. Accepted-form matching is not accuracy.

The 36 exploratory baselines passed the frozen form gate before any intervention. Selection used only exploration; 24 fresh held-out sentences in mouse/palm/date/club followed the frozen selection. Alpha=1 reuse is explicit. Six numerical smoke cases, causal-prefix checks, cache/recompute comparisons, identity and terminal controls pass. No training or weight download occurred. The original 7B failures and the task-inadequate last-word-prompt run remain separately retained.

- [Frozen protocol](frozen/protocol.json), [aligned cases](frozen/cases.jsonl), [prompt development](frozen/prompt-development-decision.json).
- [Raw records](results.jsonl), [selection receipt](selection.json), [task qualification](taskability.json), [runtime](runtime.json).
- [Independent numerical/design audit](independent-validation-v1.json): PASS, 19,609 checks; not independent human semantic assessment.
- [Fixed-case full vectors and layerwise KV](../../diagnostics/2026-10-17_marked_mechanism_vectors_01/README.md).
- [Run manifest and byte hashes](run-manifest.json). Large full-logit arrays are indexed local attachments.

analysis_v1 is retained; analysis_v2 fixes color consistency and adds raw-example interpretation without changing statistics. Preparation commits live in local audit history; frozen code and input hashes provide the public execution snapshot.
