# Stopping and Repetition: Mechanism Study

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The first round studies post-translation stopping, state patching and loop history. FFN suppression and attention follow-ups retain their own subdirectories, conditions and limitations.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- [analysis/](analysis/README.md) — Derived first-round analyses of stopping, loop history and state patching.

- [attention_history/](attention_history/README.md) — Second round: repeated-history masking and position restoration.

- [code/](code/README.md) — Execution and analysis code for this batch.

- [docs/](docs/README.md) — Project documentation, methods and learning material.

- [figures/](figures/README.md) — First-round mechanism figures and vector sources.

- [frozen/](frozen) — Source, plan and execution-code snapshots frozen for the run.

- [neuron_pilot/](neuron_pilot/README.md) — FFN suppression pilot, including a control-mismatch audit.

- [references/](references/README.md) — Reference literature and user-provided notes.

- [runs/](runs/README.md) — Raw first-round Base/Instruct execution records.

- [support/](support/README.md) — Supporting build, audit and recomputation materials.

## Files in this directory

- [COMPLETION.json](COMPLETION.json) — Recorded completion scope and outstanding limitations of that batch. Fields include: `status`, `completed_utc`, `entry_point`, `all_planned_model_runs`, `mps_released`, `primary_validation`.

- [PLAN.md](PLAN.md) — Pre-run research question, conditions and comparison plan.

- [REPORT.md](REPORT.md) — Report for the owning batch; scope and limitations are stated in its text.

- [behavior_audit.jsonl](behavior_audit.jsonl) — Audit of source outputs: first lines, lengths, stopping and repetition criteria. Fields include: `source_id`, `variant`, `term`, `shots`, `first_line`, `output_tokens`.

- [delivery_manifest.json](delivery_manifest.json) — Identity/provenance manifest for the run, sources or delivery. Fields include: `created_utc`, `files`.

- [source_manifest.json](source_manifest.json) — Identity/provenance manifest for the run, sources or delivery. Fields include: `created_utc`, `source_dir`, `release`, `files`, `checks`, `probes_sha256`.

- [validation.json](validation.json) — Saved validation checks/results, not a newly executed validation. Fields include: `validated_utc`, `status`, `behavior_rows`, `observation_specs`, `observations_run`, `observation_skips`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read the first round through PLAN.md → frozen/ → runs/ → analysis/ → REPORT.md. neuron_pilot/ contains the FFN pilot; attention_history/ contains history-masking and attention-head follow-ups. The first-round COMPLETION.json does not certify later batches. Current source paths in code/common.py follow the new layout; frozen code and historical hashes remain unchanged.

The new behavioral crossover is documented in [the behavioral study guide](../behavioral_baseline/README.md). Its 16 main records and four implementation checks are separate from the historical behavior copied into this study’s frozen/ directory; they are not additional mechanism-intervention samples.

[Return to the parent guide](../README.md)
