# How the position comparison was run

English | [中文](README_ZH.md) · [Up one level](../README.md)

<!-- directory-readme: v1 -->

The preparation script and small test identify two tokens, the last on the line naming the term and the last in the entire prompt. Follow `run.py` to see how the program saved and replaced a vector at each position. The batch script repeats the comparison across 20 terms.

### Prepare and check positions

[prepare.py](prepare.py) · [smoke.py](smoke.py)

### Single run and series

[run.py](run.py) · [run_series.py](run_series.py)
