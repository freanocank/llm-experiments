# results — Results and evidence for each batch

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

The four studies from 12 December 2026 follow changes in word choice under new demonstrations. The latest asks whether a narrow lead over the runner-up predicts a change in the first translation token.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- [runner_up_20261212/](runner_up_20261212/README.md) — First-token changes across 7,680 translations of 96 new nouns in 384 sentences, with a case viewer and offline replay.

- [alert_transfer_20261212/](alert_transfer_20261212/README.md) — Locked probability forecasts and new prompts on 60 different target nouns.

- [alert_shift_20261212/](alert_shift_20261212/README.md) — Prompt stress test with 960 new outputs and a filterable case viewer.

- [paired_senses_20261212/](paired_senses_20261212/README.md) — First study with 60 context pairs for 30 nouns and automatic diagnostics.

- [analysis/](analysis/README.md) — Summaries of measurements and saved free generations.

- [archive/](archive) — Earlier result snapshots.

- [article_factorial_20260918/](article_factorial_20260918/README.md) — Earlier article experiment crossing model type and input format.

- [article_longgen_20260918/](article_longgen_20260918/README.md) — Earlier article cases with longer generation windows.

- [baseline/](baseline/README.md) — Historical baseline layer readings and candidate scores.

- [completion/](completion/README.md) — Completed missing measurements, verification and mechanism analyses.

- [documentation_20260917/](documentation_20260917/README.md) — Saved teaching demonstrations and document migration checks.

- [four_questions_20260918/](four_questions_20260918/README.md) — Four-question supplement on scores, outputs and patching.

- [logit_lens/](logit_lens/README.md) — Earlier vocabulary-readout directory; currently empty.

- [logs/](logs/README.md) — Original run, download and failure logs.

- [patching/](patching/README.md) — Activation-patching results and shards.

- [position_controls_20260918/](position_controls_20260918/README.md) — Patching controls at term and answer positions.

- [repair_20260917/](repair_20260917) — Historical repairs, pre-edit copies and check evidence.

- [replication_20260918/](replication_20260918/README.md) — Replication across contexts and models.

- `resid/` — Local residual-state tensor attachments.

- [smoke/](smoke/README.md) — Small technical smoke-run records.

- [void/](void/README.md) — Invalidated runs and reasons, retained for traceability.

## Files in this directory

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Plans, reports and statuses belong to their own batches. Pre-repair and invalidated records remain for traceability. `position_controls_20260918/`, `replication_20260918/` and `four_questions_20260918/` address different questions. A filename or a single PASS does not establish project-wide validation.

[Return to the parent guide](../README.md)
