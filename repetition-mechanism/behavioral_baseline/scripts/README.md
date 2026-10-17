# scripts — Run, analysis and document-building utilities

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Run, analysis and document-building utilities.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [build_deliverables.py](build_deliverables.py) — Historical article builder, retained for provenance. The standalone article plan is cancelled.

- [manuscript.template.md](manuscript.template.md) — Manuscript template used by the article builder.

- [plot_results.py](plot_results.py) — Plot figures from verified generation-length records.

- [reproduce.py](reproduce.py) — Copy frozen inputs to a new directory; rerun only with explicit execution flag.

- [review_outputs.py](review_outputs.py) — Display distinct segments of saved outputs for review.

- [write_report.py](write_report.py) — Build technical reports from saved results.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Distinguish input preparation, model execution, offline analysis and report building by file role. Running historical scripts may load models or write into an old batch; use a new run directory for reruns.

The example-count article was cancelled on 2026-10-17. build_deliverables.py and manuscript.template.md are historical sources; their old article/ output directory has been removed.

[Return to the parent guide](../README.md)
