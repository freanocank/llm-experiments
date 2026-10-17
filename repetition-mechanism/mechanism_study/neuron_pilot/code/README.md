# code — Execution and analysis code for this batch

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Execution and analysis code for this batch.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [analyze.py](analyze.py) — Recompute metrics and checks for its owning batch.

- [audit_energy_precision.py](audit_energy_precision.py) — Audit numerical precision of magnitude-matching controls.

- [build_report.py](build_report.py) — Build the batch report from saved analysis results.

- [components.py](components.py) — FFN candidate-discovery and intervention-control components.

- [run.py](run.py) — Execute the model experiment for its owning batch.

- [test_controls.py](test_controls.py) — Script; purpose quoted from its module description above..

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Distinguish input preparation, model execution, offline analysis and report building by file role. Running historical scripts may load models or write into an old batch; use a new run directory for reruns.

[Return to the parent guide](../README.md)
