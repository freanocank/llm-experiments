# code — Execution and analysis code for this batch

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Execution and analysis code for this batch.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [analyze_heads.py](analyze_heads.py) — Audit selected heads, mask positions and per-trial comparisons.

- [head_router.py](head_router.py) — Synthetic-sequence probes and selected-head masking.

- [run_heads.py](run_heads.py) — Run head-level candidate ranking and interventions.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Distinguish input preparation, model execution, offline analysis and report building by file role. Running historical scripts may load models or write into an old batch; use a new run directory for reruns.

[Return to the parent guide](../README.md)
