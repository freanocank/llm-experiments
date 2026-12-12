# Study 11 · From first moves to two-step arrival

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Results](outputs/outcomes.md) · [Protocol](inputs/plan.md) · [Engine traces](outputs/enacted.jsonl) · [Manifest](run-manifest.json)

The 24 Study 10 rooms were reused with original C/D markers, stored as A/B. Each of five policies made two local dsh decisions per target, even after incorrect first moves. The second observation came from the selected action's real NLE branch. A second pass executed each two-step policy from its seed and checked both frames. This is an offline state tree with no cross-step memory.

The fixed layer 24 shift got 2/48 first moves right and reached 0/48 targets. The matched permutation reached 0/48. Every room difference was zero, yielding p = 1 by design. A neutral sentence reached 15/48. A neutral sentence with both relative coordinates reached 41/48, with both targets reached in 17/24 rooms. This descriptive control changes both length and information.

The 480 proposals used 293 distinct prompts with deterministic same-room reuse. Fixed O1–O16 preceded direction scoring at O17. All 192 overlapping first-step scores and actions matched Study 10. Arrival means the agent was standing on the experimental marker after two actual game steps.

- `inputs/` contains protocols, environment, Agent and validation code. `outputs/` contains receipts, scores, local activations and NLE traces. `logs/` records acquisition and verification.
- `bash inputs/reproduce.sh verify` scores offline. `full` adds NLE replay, model hashes and tokenization. `python3 -B inputs/audit_archive.py` checks the sealed inventory. `bash inputs/reproduce.sh new 2026-12-12_nle_arrival_repeat01` runs new inference in an unused sibling with Study 10 vectors, MLX weights, Metal, dsh, Node and NLE 1.3.0. Set NLE_PY, MLX_PY and LOCAL_MODEL_ROOT as needed.
