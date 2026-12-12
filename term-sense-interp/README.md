# Game-Term Senses and Contexts

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

[Will the first token change after four identical translations?](results/runner_up_20261212/README.md) · [Results for 96 new words](results/runner_up_20261212/outcomes.csv)

[Forecasts for 60 new words](results/alert_transfer_20261212/README.md) · [The monitor example and report (Chinese)](results/alert_transfer_20261212/研究报告.md) · [Item-level data](results/alert_transfer_20261212/outcomes.csv)

Studies sense selection for English game terms across contexts, retaining dataset construction, model scoring and generation, interventions, historical replications and notes on human review.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Subdirectories

- `.venv/` — Local Python environment; installed packages not expanded.

- [data/](data/README.md) — Raw terminology, contexts and constructed experiment inputs.

- [docs/](docs/README.md) — Learning materials, methods and historical documentation.

- [outputs/](outputs/README.md) — Availability of review materials.

- [results/](results/README.md) — Results and evidence for each batch.

- [scripts/](scripts/README.md) — Terminology experiment runners, scoring, analysis, downloads and historical repair tools.

- [tests/](tests/README.md) — Program checks; some experiment tests load models.

## Files in this directory

- [.gitignore](.gitignore) — Git rules retaining text evidence while excluding local assets.

- [HANDOFF.md](HANDOFF.md) — Handoff notes and task boundaries.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Use `docs/` to understand the questions and metrics. `data/` holds inputs, `scripts/` holds preparation, execution and analysis code, `results/` keeps batch-specific outputs and evidence, and `outputs/` holds human-review workbooks. Script numbers do not define a run-all pipeline. Candidate scores, free generations and human semantic reviews are different outcomes.

[Return to the parent guide](../README.md)
