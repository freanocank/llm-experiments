# Which history was hidden?

English | [中文](README_ZH.md)

<!-- directory-readme: v1 -->

Masking kept the input and position IDs fixed. It changed which past positions attention could read before continuing from the same starting point. The [follow-up](../head_followup/code/README.md) targets individual heads.

**Check position selection and tests**

[routing.py](routing.py) · [test_routing.py](test_routing.py)

**Trace execution, analysis and reporting**

[run.py](run.py) · [analyze.py](analyze.py) · [build_report.py](build_report.py)

[Back to the mechanism study](../../README.md)
