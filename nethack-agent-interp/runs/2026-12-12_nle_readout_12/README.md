# Study 12 · Readout with perpendicular goal locations

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Two planned comparisons](outputs/readout.md) · [Coordinate binding control](outputs/coord_check.md) · [Archived checks](outputs/archived.md) · [Manifest](run-manifest.json)

Screening 2,020 NLE starts produced 24 new rooms without mirrored or rotated 9×9 matches to 328 previous rooms. Twelve central 5×5 crops recur. The goals are two steps away on perpendicular axes. We counterbalanced their labels, requested each target and varied the legend over four directions plus a neutral control. The target appears at input position 440 or 445. O17 supplies the four logits after fixed O1–O16.

With direction legends the original choices got 106/384 correct. Subtracting logits of the other request on the same labeled map yielded 194/384 correct offline. The paired decoder passed the comparison against raw decisions but failed against neutral prompts. When the legend happened to indicate the right move, accuracy dropped from 96/96 to 40/96. The decoder needs two requests. It was never executed in the game.

A [supplemental protocol](inputs/coord_plan.md) followed the Study 11 result and reused these 24 rooms. On original labels each policy made 96 fresh dsh proposals in 48 two-step trials. True coordinate tables reached 22 targets, exchanged bindings reached 2 and omitting the table reached 11. Only one room reached both targets with valid tables. True and exchanged tables were 518 tokens on every common observation. First actions can change later observations.

- `inputs/` holds protocols, model configuration, acquisition and independent verification. `outputs/` holds locks, 480 primary calls, transition records, additional receipts and results. `logs/` holds acquisition and validation logs.
- `bash inputs/reproduce.sh verify` reconstructs outcomes. `full` adds screening, retokenization, 384 branches and 144 policy replays. `python3 -B inputs/audit_archive.py` checks the manifest inventory.
- `bash inputs/reproduce.sh new 2026-12-12_nle_readout_repeat01` runs inference in an unused sibling with local MLX weights, Metal, Node, dsh, NLE 1.3.0, NumPy and SciPy. Override NLE_PY, MLX_PY and LOCAL_MODEL_ROOT as needed.
