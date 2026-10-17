# code — Execution and analysis code for this batch

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Execution and analysis code for this batch.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [analyze.py](analyze.py) — Recompute metrics and checks for its owning batch.

- [build_report.py](build_report.py) — Build the batch report from saved analysis results.

- [routing.py](routing.py) — Control which historical positions attention can read.

- [run.py](run.py) — Execute the model experiment for its owning batch.

- [test_routing.py](test_routing.py) — Model-free boundary and count checks for history-position masking.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Distinguish input preparation, model execution, offline analysis and report building by file role. Running historical scripts may load models or write into an old batch; use a new run directory for reruns.

[Return to the parent guide](../README.md)
