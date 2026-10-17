# code — Execution and analysis code for this batch

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Execution and analysis code for this batch.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [prepare.py](prepare.py) — Prepare/freeze run inputs and plan; do not overwrite historical batches.

- [run.py](run.py) — Execute the model experiment for its owning batch.

- [run_series.py](run_series.py) — Python utility; inspect the code to establish its specific role.

- [smoke.py](smoke.py) — Python utility; inspect the code to establish its specific role.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Distinguish input preparation, model execution, offline analysis and report building by file role. Running historical scripts may load models or write into an old batch; use a new run directory for reruns.

[Return to the parent guide](../README.md)
