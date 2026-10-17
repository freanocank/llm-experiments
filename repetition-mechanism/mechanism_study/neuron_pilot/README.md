# neuron_pilot — FFN suppression pilot, including a control-mismatch audit

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

FFN suppression pilot, including a control-mismatch audit.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- [code/](code/README.md) — Execution and analysis code for this batch.

- [frozen/](frozen) — Frozen inputs, plans or execution code.

- [precision_audit/](precision_audit/README.md) — Post-run numerical audit of magnitude-matched random controls.

- [results/](results/README.md) — Results and evidence for each batch.

- `vectors/` — Local tensor attachments omitted from normal Git clones.

## Files in this directory

- [INFERENCE_RELEASED.json](INFERENCE_RELEASED.json) — Record that inference resources were released. Fields include: `released`, `completed_utc`.

- [PLAN.md](PLAN.md) — Pre-run research question, conditions and comparison plan.

- [REPORT.md](REPORT.md) — Report for the owning batch; scope and limitations are stated in its text.

- [aggregate_results.csv](aggregate_results.csv) — Aggregated FFN suppression and chat-preservation results. Fields include: `shots`, `k`, `mode`, `trials`, `prefix_min`, `prefix_max`.

- [analysis.log](analysis.log) — Terminal output containing progress or failure evidence.

- [analysis_initial_failure.log](analysis_initial_failure.log) — Terminal output containing progress or failure evidence.

- [chat_preservation.csv](chat_preservation.csv) — Preservation of chat first lines, full outputs and stopping under intervention. Fields include: `heldout_shots`, `k`, `arm`, `chat_record`, `original`, `first_line`.

- [control_test.log](control_test.log) — Terminal output containing progress or failure evidence.

- [derived_results.json](derived_results.json) — Derived metrics/results written by analysis code. Fields include: `validation`, `aggregates`, `target_trials`, `target_chat_changes`.

- [energy_control_failures.json](energy_control_failures.json) — Cases where random magnitude-matched controls failed numerical requirements.

- [interpretation.md](interpretation.md) — Interpretation of the FFN pilot and its control limitations.

- [loop_results.csv](loop_results.csv) — Looping, stopping and full outputs for the FFN intervention conditions. Fields include: `heldout_shots`, `k`, `arm`, `original_cycle_prefix_tokens`, `deviated`, `eos`.

- [precision_audit.log](precision_audit.log) — Terminal output containing progress or failure evidence.

- [report_section.md](report_section.md) — FFN pilot section incorporated into the parent report.

- [validation.json](validation.json) — Saved validation checks/results, not a newly executed validation. Fields include: `status`, `core_checks`, `energy_match_checks`, `energy_failed_loop_trials`, `energy_failed_chat_trials`, `validated_utc`.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

FFN suppression pilot and numerical audit. Start with `PLAN.md` and `REPORT.md`, and read control-matching failures together with `precision_audit/`. Original trials live in `results/`; tensors are local in `vectors/`.

[Return to the parent guide](../README.md)
