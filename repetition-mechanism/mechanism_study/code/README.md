# code — Execution and analysis code for this batch

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Execution and analysis code for this batch.

This guide lists only the direct contents of this directory. Continue in a child directory's README for its details.

## Files in this directory

- [analyze.py](analyze.py) — Recompute metrics and checks for its owning batch.

- [audit_old.py](audit_old.py) — Audit earlier saved outputs without loading models.

- [build_report.py](build_report.py) — Build the batch report from saved analysis results.

- [common.py](common.py) — Provenance, token-cycle and position utilities.

- [compare_cached_trace.py](compare_cached_trace.py) — Compare saved computational-path readings for identical token histories.

- [engine.py](engine.py) — Engine for position-level observations and internal-state interventions.

- [experiments.py](experiments.py) — Registered observation, stopping and loop comparison designs.

- [freeze.py](freeze.py) — Freeze behavioral sources and check inference-resource release.

- [plot.py](plot.py) — Create static research figures from saved results.

- [run.py](run.py) — Execute the model experiment for its owning batch.

- [test_common.py](test_common.py) — Model-free cycle-detector checks: primitive periods, boundaries, EOS and non-cycles.

- `README.md` / `README_ZH.md` — English and Chinese guides for this directory; switch using the links at the top.

## Reading and use

Distinguish input preparation, model execution, offline analysis and report building by file role. Running historical scripts may load models or write into an old batch; use a new run directory for reruns.

[Return to the parent guide](../README.md)
