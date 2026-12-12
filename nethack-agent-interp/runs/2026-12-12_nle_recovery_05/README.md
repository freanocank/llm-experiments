# Can an agent recover from revisiting a cell?

[English](README.md) | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Working paper with English abstract](outputs/paper.pdf) · [32 paired starts](outputs/cases.md) · [Manuscript](paper.md) · [Plan](inputs/plan.md) · [Manifest](run-manifest.json)

On 32 filtered natural NetHack starts, a local Qwen3.5-4B 4-bit model proposed one direction per dsh agent session. Each proposal used a 9×9 view, a goal and the full coordinate history. We fixed the tool prefix through O16 and scored the first direction token at O17. Identical inputs reused deterministic proposals. The task allowed eight orthogonal keypresses, including blocked moves. The model did not see the numerical budget.

## Evidence

- The [main comparisons](outputs/statistics.json) and [two-way state swaps](outputs/intervene.jsonl) show no action difference between true and false flags at 27 eligible first revisits. External novelty prioritization yielded 10/32 arrivals versus 4/32 for legal moves alone. Paired exact p=.03125, Holm p=.125. None of four planned tests passed at .05.
- Explicit detection had 27/27 true positives and only 9/27 true negatives in the default order. Changing the question frame recovered all negatives. See [matching](outputs/detect_report.md), [margins](outputs/detect_margin.md), [group calibration](outputs/calibrate.md) and [format controls](outputs/detect_bridge.md).
- Correct directional labels led to a new cell in all 26 eligible cases. Baseline, [one cue](outputs/advice_summary.json) and [repeated cues](outputs/repeat_summary.json) reached the goal on 4, 5 and 6 starts respectively. See [prompts](outputs/advice.jsonl) and [baseline](outputs/base.jsonl).
- [Offline swaps](outputs/cuepatch_report.md) at O16 layer 24 recovered 10/26 new-cell choices under inverted cues. The subsequent [handoff](inputs/handoff.py) executed 128 [trajectories](outputs/handoff_routes.jsonl) in NLE using dsh. Both swaps and both control conditions [reached the same four goals](outputs/handoff_summary.json), all without a trigger.
- [Timing controls](outputs/ceiling.md) and [forced first steps](outputs/ceiling_paths.jsonl) separate budget failures from poor choices. Of 22 still-solvable cases, four could no longer succeed after any immediate new-cell move. Only two required an immediate return. See [all decisions](outputs/downstream.json).
- [Order permutations](outputs/enum.md) and [readout transfer](outputs/probe_report.md) reanalyze Study 04. No new model calls were made for these two analyses.

The 480 trajectories (3,329 keys) and 189 additional suffixes share 32 starts selected from 3,275 candidates. The unit of inference is a start. The post hoc analyses use the same data. This short navigation task did not test unassisted long-term memory, full-game performance or the isolated contribution of the ASCII map.

## Reproduction

Run from this directory with assertions enabled. [Offline verification](logs/verify.log) needs Python 3.11+, NumPy, Study 04 and the local tensors. [Full verification](logs/full.log) also checks model files, tokenization and NLE 1.3.0 replay. Both were run on this archive. An [early screening assertion](logs/seed.log) was corrected before inference and [screening restarted](logs/seeds.log). An empty patch_queries.jsonl records a fully cached binary-flag continuation.

```sh
bash inputs/reproduce.sh verify
bash inputs/reproduce.sh full
python3 -B inputs/audit_archive.py
```

For a new sibling use `bash inputs/reproduce.sh new 2026-12-13_nle_recovery_repeat01` with local dsh, Node, macOS Metal and the [model files](inputs/config.json). Override MLX_PY, NLE_PY and LOCAL_MODEL_ROOT as needed. Strict checks can stop on changed counts. Full verification checks internal consistency. A second fresh acquisition has not been run. Compare a completed rerun from the original directory with `python3 -B inputs/audit_archive.py --compare ../2026-12-13_nle_recovery_repeat01`. The manuscript, manual probe report and preflight history stay in the original run. Render on a copy with markdown-it-py, Playwright Chromium and Chinese fonts.

[Study 04](../2026-12-12_nle_transfer_04/README.md) · [Reports](../../reports/README.md) · [Project](../../README.md)
