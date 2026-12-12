# Will the action flip with the map?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

**Completed, checks passed, screening criterion missed.** The local [Qwen3.5-4B run](run-manifest.json) made 8 valid proposals, chose the only open neighbor in 5/8 trials and solved both maps in 1/4 pairs. The [plan](inputs/pilot.json) required 8 valid calls and at least 3 successful pairs. The four handoff prompts were withheld.

| Pair | Open cells in order | Agent output | Both correct |
|---|---|---|---|
| s02 → s05 | east → west | east → west | yes |
| s03 → s07 | north → south | south → south | no |
| s04 → s08 | west → east | north → east | no |
| s01 → s06 | north → south | south → south | no |

The [first 16 output tokens](outputs/decisions.jsonl) match across the eight calls. Token 17 gives the direction. On s03 → s07 the log score of south minus north rises from 1.125 to 1.875, and on s01 → s06 from 1.375 to 1.750. Both choices stay south. The stored scores tie east and south on s08. These rounded scores cannot establish a causal mechanism. The two vertical pairs are reflections of the same shape. Each prompt ran once. No game moves were executed.

[Agent](inputs/agent.mjs) and [runner](inputs/run.py) use an isolated dsh agent loop with a local MLX adapter over stdio. [Inputs](inputs/directions.jsonl), [evaluator key](inputs/directions-key.json) and [screening results](outputs/screen.json) are separate. Use `python3 -B scripts/check_mirror.py` from the research folder. The optional `--tokenizer` mode uses local tokenizer files only. A rerun requires a new batch and a copy of the frozen inputs.
