# How predictions and state transfers were computed

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Start with the inputs and observation sites, then inspect the model computation. See the [preserved files](../frozen/) for the versions used at the time.

**Review original outputs, preserve inputs and define shared rules**

[audit_old.py](audit_old.py) · [freeze.py](freeze.py) · [common.py](common.py)

**Trace conditions, model operations and execution order**

[experiments.py](experiments.py) · [engine.py](engine.py) · [run.py](run.py)

**Inspect shared tests and the prefix computation check**

[test_common.py](test_common.py) · [compare_cached_trace.py](compare_cached_trace.py)

**Follow the analysis, plotting and reporting steps**

[analyze.py](analyze.py) · [plot.py](plot.py) · [build_report.py](build_report.py)

[Back to the parent guide](../README.md)
