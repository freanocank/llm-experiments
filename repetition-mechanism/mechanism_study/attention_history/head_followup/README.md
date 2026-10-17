# head_followup — Select heads using synthetic sequences, then test natural loops

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Select heads using synthetic sequences, then test natural loops.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- [code/](code/README.md) — Execution and analysis code for this batch.

- [frozen/](frozen) — Frozen inputs, plans or execution code.

- [runs/](runs/README.md) — Raw runs organized by model or batch.

- [startup_failed_path_check/](startup_failed_path_check/README.md) — Preserved startup attempt that failed path checks.

## Files in this directory

- [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json) — Record that inference resources were released. Fields include: `released`, `completed_utc`.

- [PLAN.md](PLAN.md) — Pre-run research question, conditions and comparison plan.

- [analysis.log](analysis.log) — Terminal output containing progress or failure evidence.

- [derived_results.json](derived_results.json) — Derived metrics/results written by analysis code. Fields include: `validation`, `comparisons`, `phase_comparisons`, `trials`.

- [head_comparisons.csv](head_comparisons.csv) — Per-case targeted-head comparisons against sham and random-head controls. Fields include: `record_id`, `k`, `sham_prefix`, `target_prefix`, `target_eos`, `random_prefixes`.

- [phase_comparisons.csv](phase_comparisons.csv) — Per-case target-phase versus other-phase restoration comparisons. Fields include: `record_id`, `target_prefix`, `target_eos`, `other_phase_prefixes`, `selective_vs_all_three`.

- [run.log](run.log) — Terminal output containing progress or failure evidence.

- [selected_heads.csv](selected_heads.csv) — Head indices, ranks and scores selected using synthetic sequences. Fields include: `k`, `rank`, `block`, `head_zero_based`, `score`.

- [trial_results.csv](trial_results.csv) — Per-intervention text, original-cycle continuation lengths and stopping readouts. Fields include: `record_id`, `k`, `arm`, `seed`, `original_cycle_prefix_tokens`, `eos`.

- [validation.json](validation.json) — Saved validation checks/results, not a newly executed validation. Fields include: `status`, `validated_utc`, `trials`, `shams_exact`, `probe_sequences`, `scored_heads`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

This batch selects candidate attention heads using synthetic copy probes before testing interventions in natural loops. `selected_heads.csv` records selection, `trial_results.csv` holds individual outcomes, and comparison tables contrast targets with controls. The initial path-check failure is retained separately.

[Return to the parent guide](../README.md)
