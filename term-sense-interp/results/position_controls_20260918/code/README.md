# How the position comparison was run

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

Start with the preparation and small test to locate the last token on the term line and the last token in the full prompt. Then follow a single run to see how a state was captured and replaced. The series driver repeats the comparison for the 20 terms.

### Prepare and check positions

[prepare.py](prepare.py) · [smoke.py](smoke.py)

### Single run and series

[run.py](run.py) · [run_series.py](run_series.py)
