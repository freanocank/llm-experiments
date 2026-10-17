# interpretability — Sub-batch or supporting material for the owning experiment; see its local file descriptions

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Sub-batch or supporting material for the owning experiment; see its local file descriptions.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- [document_before/](document_before/README.md) — Sub-batch or supporting material for the owning experiment; see its local file descriptions.

- [figures/](figures/README.md) — Figures and editable figure sources.

## Files in this directory

- [ace_case.csv](ace_case.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `model`, `term`, `condition`, `completed_blocks`, `margin`, `final_output_margin`.

- [ace_walkthrough.py](ace_walkthrough.py) — Script; purpose quoted from its module description above..

- [ace_walkthrough.stdout.txt](ace_walkthrough.stdout.txt) — Saved standard output.

- [analyze.py](analyze.py) — Recompute metrics and checks for its owning batch.

- [analyze.stdout.txt](analyze.stdout.txt) — Saved standard output.

- [build_report.py](build_report.py) — Build the batch report from saved analysis results.

- [document_changes.json](document_changes.json) — Structured configuration/support record; field meanings are not guessed from the name.

- [early_late_signs.csv](early_late_signs.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `model`, `condition`, `threshold`, `n`, `final_negative`, `earlier_positive_final_negative`.

- [figures_manifest.json](figures_manifest.json) — Identity/provenance manifest for the run, sources or delivery.

- [final_output_contrasts.csv](final_output_contrasts.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `model`, `comparison`, `n`, `mean`, `median`, `sd`.

- [final_validation.json](final_validation.json) — Saved validation checks/results, not a newly executed validation. Fields include: `independent_key_claim_checks`, `source_and_manifest_hashes_unchanged`, `figure_table_bindings_verified`, `local_links_valid`, `plot_stderr_empty`, `model_inference_run_this_analysis`.

- [lens_conditions.csv](lens_conditions.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `model`, `condition`, `completed_blocks`, `n`, `mean`, `median`.

- [lens_contrasts.csv](lens_contrasts.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `model`, `comparison`, `completed_blocks`, `n`, `mean`, `median`.

- [lens_per_term.csv](lens_per_term.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `model`, `term`, `condition`, `completed_blocks`, `margin`.

- [patch_contrasts.csv](patch_contrasts.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `model`, `completed_blocks`, `comparison`, `n`, `mean`, `median`.

- [patch_modes.csv](patch_modes.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `model`, `completed_blocks`, `raw_layer`, `mode`, `n`, `mean`.

- [patch_per_term.csv](patch_per_term.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `model`, `term`, `completed_blocks`, `mode`, `donor_term`, `shift`.

- [plot.py](plot.py) — Create static research figures from saved results.

- [plot.stderr.txt](plot.stderr.txt) — Saved error/diagnostic output.

- [plot.stdout.txt](plot.stdout.txt) — Saved standard output.

- [sensitivity.csv](sensitivity.csv) — Per-case or aggregate table for the batch; column names are in its first row. Fields include: `model`, `completed_blocks`, `scope`, `comparison`, `n`, `mean`.

- [verification.json](verification.json) — Structured configuration/support record; field meanings are not guessed from the name. Fields include: `checked_at`, `checks`, `sources`, `protected_files_unchanged`, `dataset_sha256`, `analysis_script_sha256`.

- [研究目的与机制证据.md](%E7%A0%94%E7%A9%B6%E7%9B%AE%E7%9A%84%E4%B8%8E%E6%9C%BA%E5%88%B6%E8%AF%81%E6%8D%AE.md) — Explanatory, analytical or historical document; consult its directory and text.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Read these materials with the owning experiment's plan, sources and report. This README is later-added directory documentation, not a record of rerunning or validating results.

[Return to the parent guide](../README.md)
