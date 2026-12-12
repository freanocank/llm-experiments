# Where the state transfer happens

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

`experiments.py` specifies which two runs to compare and which internal state to copy. `engine.py` applies the change at the last token and continues generation. The [original files](../frozen/) preserve the code used in the experiment. The input path in `common.py` changed when the directories moved.

For the case where incremental generation chose a newline but recomputing the same text chose an end token, see `compare_cached_trace.py` and the [comparison table](../analysis/cached_vs_prefill.csv).

- **Original answers, input preparation and shared rules**  [audit_old.py](audit_old.py) · [freeze.py](freeze.py) · [common.py](common.py)
- **Trial design, model operations and execution**  [experiments.py](experiments.py) · [engine.py](engine.py) · [run.py](run.py)
- **Tests and cache comparison**  [test_common.py](test_common.py) · [compare_cached_trace.py](compare_cached_trace.py)
- **Analysis, figures and report**  [analyze.py](analyze.py) · [plot.py](plot.py) · [build_report.py](build_report.py)

[Mechanism study](../README.md)
