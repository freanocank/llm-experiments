# Study 10 · Fixed shifts learned on previous rooms

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Tests and results](outputs/results.md) · [Free generation](outputs/free.md) · [Protocol](inputs/plan.md) · [Manifest](run-manifest.json)

Mean O16 differences between neutral and coordinate prompts from Study 08 were fixed before intervention. Selection by legend direction gives the axis but never the correct side. A pooled control ignores the axis. We measured four O17 logits. The target letter sits at token 317 or 322 for A/B and 440 or 445 for C/D, one-based.

From 2,178 candidates we selected 24 new NLE starts and verified 192 routes. The 9×9 observations exclude rotated and mirrored matches to 304 old starts, but 18 central 5×5 crops recur. Both templates showed positive target interactions in all 24 shared rooms. Layer 20 head 12 lowered the cue margin more than the norm-matched head 16 control. Layer 24 shifted correct first steps from 3/192 to 31/192, with 17 opposite-target errors. Its planned net-score test failed. The head result does not establish a navigation circuit.

There were 384 fresh constrained requests, 96 free requests and 96 archived replays. Two free neutral calls differed from constrained decoding, one on a tie and one on a 0.125 gap of unresolved origin. The 288 recipients underwent 2,592 operations including identity controls. Counterfactual decisions were scored offline.

- `inputs/` contains plans, harness, model configuration, intervention and independent verification code. `outputs/` contains locks, maps, receipts, local tensors and statistics. `logs/` contains acquisition and validation records.
- `bash inputs/reproduce.sh verify` recomputes six shifts, 864 baseline vectors' intervention hashes, choices and statistics. `full` adds NLE 1.3.0 screening, replay and retokenization. `python3 -B inputs/audit_archive.py` checks file provenance.
- `bash inputs/reproduce.sh new 2026-12-12_nle_causal_repeat01` runs fresh inference in an unused sibling with Study 08 local tensors, MLX weights, Metal, Python, NumPy, SciPy, Node and dsh. Override LOCAL_MODEL_ROOT, NLE_PY and MLX_PY as needed.
